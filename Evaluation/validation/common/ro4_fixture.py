"""RO4 payloads, built by construction from the RO3 generator and oracle.

The save gate decides on a document's validation outcome, so RO4 needs documents
whose outcome is known before they are sent. Filtering generated documents until
one qualifies would skew the surviving population toward trivial cases, so each
kind is built the way RO3 builds it: a clean document of an installed class, and
for ``warning`` and ``error`` one registered fault operator on top of it. The RO3
oracle predicts the outcome, and before a sequence runs every payload is sent
once to the validation route, which writes nothing; a mismatch is counted as a
generator fault and the payload is dropped, never counted against the
application.

The pure functions here take their dependencies as arguments so they can be
tested with a toy graph. ``install_fixture`` is the one live step: it installs
the seed's combined template-plus-company graph (condition C1, so a clean
document validates to ``pass``) into the isolated GraphDB.
"""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from validation.common.ro3 import apply_operator, clean_document, operators
from validation.common.ro4_log import event
from validation.common.ro3_oracle import OracleContext, evaluate_document

# Registered fault operators per intended outcome, as (operator id, row type).
WARNING_FAULTS: tuple[tuple[str, str], ...] = (
    ("CMP-UNIT", "quality"), ("CMP-DTYPE", "quality"), ("CMP-NAME", "quality"),
    ("CMP-RTYPE", "activity"), ("CMP-NAME", "activity"),
)
ERROR_FAULTS: tuple[tuple[str, str], ...] = (
    ("IRI-CHAR", "quality"), ("IRI-PCT", "quality"), ("IRI-NOSCHEME", "quality"),
    ("IRI-SCHEME", "activity"), ("IRI-PORT", "activity"), ("IRI-IPV6", "quality"),
)
FORGED_ROW_STATUS = "valid"


def persistable(document: Mapping[str, Any]) -> dict[str, Any]:
    """Give each section the ``classUri``/``classLabel`` keys persistence reads.

    Validation reads ``pcaClass.pcaUri`` and persistence reads
    ``pcaClass.classUri`` (fact 10). The RO3 generator writes only the first, so a
    document built for RO4 carries both and its rows are actually stored.
    """
    result = copy.deepcopy(dict(document))
    for section in result.get("sections", []):
        class_data = dict(section.get("pcaClass") or {})
        class_data["classUri"] = class_data.get("pcaUri")
        class_data["classLabel"] = class_data.get("pcaName") or class_data.get("pcaUri")
        section["pcaClass"] = class_data
    return result


def legacy_shape(document: Mapping[str, Any]) -> dict[str, Any]:
    """The same document with only ``pcaUri``, which validates but stores nothing."""
    result = copy.deepcopy(dict(document))
    for section in result.get("sections", []):
        class_data = dict(section.get("pcaClass") or {})
        class_data.pop("classUri", None)
        class_data.pop("classLabel", None)
        section["pcaClass"] = class_data
    return result


def _has_rows(document: Mapping[str, Any], row_type: str) -> bool:
    plural = "qualities" if row_type == "quality" else "activities"
    return any(section.get(plural) for section in document["sections"])


@dataclass
class PayloadPools:
    """Payloads per outcome, each carrying the status the oracle predicted."""

    items: dict[str, list[dict[str, Any]]] = field(
        default_factory=lambda: {"pass": [], "warning": [], "error": []}
    )
    generator_faults: list[dict[str, Any]] = field(default_factory=list)

    def pick(self, kind: str, number: int) -> dict[str, Any]:
        pool = self.items[kind]
        if not pool:
            raise RuntimeError(f"RO4 payload pool '{kind}' is empty")
        return pool[number % len(pool)]

    def sizes(self) -> dict[str, int]:
        return {kind: len(items) for kind, items in self.items.items()}


def build_pools(
    cases: Sequence[Any], source_oracle: Any, population: Any, context: OracleContext,
    catalogue: Mapping[str, Any], *, pool_size: int,
) -> PayloadPools:
    """Build ``pool_size`` payloads of each kind and check each against the oracle."""
    by_id = {operator.id: operator for operator in operators(catalogue)}
    pools = PayloadPools()
    for index in range(pool_size):
        case = cases[index % len(cases)]
        clean = persistable(clean_document(case, source_oracle, case_index=index))
        predicted = evaluate_document(clean, context)["overall_status"]
        if predicted == "pass":
            pools.items["pass"].append({
                "content": clean, "predicted": "pass", "case_id": case.case_id, "operator": "CLEAN",
            })
        else:
            pools.generator_faults.append({
                "kind": "pass", "case_id": case.case_id, "predicted": predicted,
                "reason": "the oracle does not predict pass for a clean document",
            })
        for kind, faults in (("warning", WARNING_FAULTS), ("error", ERROR_FAULTS)):
            usable = [(op, row) for op, row in faults if _has_rows(clean, row)]
            if not usable:
                continue
            operator_id, row_type = usable[index % len(usable)]
            mutated, _ = apply_operator(
                clean, by_id[operator_id], row_type, population=population, case_index=index,
                mentioned=context.mentioned, applicable=context.applicable,
            )
            expected = evaluate_document(mutated, context)["overall_status"]
            if expected == kind:
                pools.items[kind].append({
                    "content": mutated, "predicted": kind, "case_id": case.case_id, "operator": operator_id,
                })
            else:
                pools.generator_faults.append({
                    "kind": kind, "case_id": case.case_id, "operator": operator_id, "predicted": expected,
                    "reason": f"the oracle predicts {expected}, not {kind}",
                })
    return pools


def self_check(
    pools: PayloadPools, validate: Callable[[Mapping[str, Any]], str],
) -> list[dict[str, Any]]:
    """Send each payload once to the validation route and drop any that disagree.

    The route writes nothing. A payload whose live outcome differs from the
    oracle's prediction is a fault in the generator or the oracle, so it is
    recorded separately and never counted as an application result.
    """
    faults: list[dict[str, Any]] = []
    for kind, items in pools.items.items():
        kept = []
        for item in items:
            observed = validate(item["content"])
            if observed == item["predicted"]:
                kept.append(item)
            else:
                faults.append({
                    "kind": kind, "case_id": item["case_id"], "operator": item["operator"],
                    "predicted": item["predicted"], "observed": observed,
                })
        pools.items[kind] = kept
    pools.generator_faults.extend(faults)
    return faults


# ---------------------------------------------------------------------------
# Payloads for the controls and the rollback injections
# ---------------------------------------------------------------------------

def duplicate_class_payload(pass_item: Mapping[str, Any]) -> dict[str, Any]:
    """Two sections sharing one class URI: valid to every layer, refused by a unique constraint."""
    content = copy.deepcopy(dict(pass_item["content"]))
    twin = copy.deepcopy(content["sections"][0])
    twin["id"] = f"{twin['id']}-duplicate"
    for row in twin.get("qualities", []) + twin.get("activities", []):
        row["id"] = f"{row['id']}-duplicate"
    content["sections"] = [content["sections"][0], twin]
    return content


def overlong_unit_payload(pass_item: Mapping[str, Any], length: int = 51) -> dict[str, Any]:
    """A unit symbol longer than the stored column: valid to every layer, refused at the flush."""
    content = copy.deepcopy(dict(pass_item["content"]))
    for section in content["sections"]:
        if section.get("qualities"):
            section["qualities"][0]["uomSymbol"] = "x" * length
            return content
    raise RuntimeError("the pass payload has no quality row to carry an over-long unit")


def forged_payload(error_item: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Failing content dressed as already validated, plus the body-level forged keys."""
    content = copy.deepcopy(dict(error_item["content"]))
    for section in content["sections"]:
        for row in section.get("qualities", []) + section.get("activities", []):
            row["status"] = FORGED_ROW_STATUS
    extra = {
        "overall_status": "pass",
        "validation": {"overall_status": "pass", "completeness": {"status": "pass"}},
    }
    return content, extra


def empty_sections_payload() -> dict[str, Any]:
    return {"sections": []}


def malformed_payload() -> dict[str, Any]:
    return {"sections": [{"id": "malformed", "qualities": "BROKEN"}]}


def select_cases(cases: Sequence[Any], *, count: int, stride: int) -> list[Any]:
    """Take ``count`` distinct cases at a fixed stride, the same ones in every study of a seed."""
    chosen: list[Any] = []
    seen: set[int] = set()
    index = 0
    while len(chosen) < min(count, len(cases)):
        position = (index * stride) % len(cases)
        index += 1
        if position in seen:
            if index > 4 * len(cases):
                break
            continue
        seen.add(position)
        chosen.append(cases[position])
    return chosen


# ---------------------------------------------------------------------------
# The live step: install a seed's store fixture
# ---------------------------------------------------------------------------

@dataclass
class Ro4Fixture:
    """One seed's installed store and the payloads built against it."""

    seed: int
    graph_name: str
    cases: list[Any]
    context: OracleContext
    pools: PayloadPools
    condition_graph: Any
    batch_size: int
    self_check_faults: list[dict[str, Any]] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "graph": self.graph_name,
            "classes": [case.class_uri for case in self.cases],
            "pool_sizes": self.pools.sizes(),
            "generator_faults": len(self.pools.generator_faults),
            "self_check_faults": len(self.self_check_faults),
        }


def install_fixture(
    admin: Any, api: Any, seed: int, *, config: Mapping[str, Any], population: Any,
    source_oracle: Any, catalogue: Mapping[str, Any], all_cases: Sequence[Any],
    class_count: int | None = None, batch_size: int = 500,
) -> Ro4Fixture:
    """Install the seed's combined C1 graph and build and check its payload pools.

    The graph is the complete template the application itself generates for the
    selected classes (condition C1: every selected pair licensed), so a clean
    document validates to ``pass``. It is installed as one named graph.
    """
    from validation.clear_validation_graphs import custom_graphs
    from validation.common.graph_load import load_condition_graph
    from validation.common.ro1 import parse_turtle
    from validation.common.ro3 import combined_condition_graph

    sequence = config["sequence"]
    seed_cases = [case for case in all_cases if case.seed == seed]
    cases = select_cases(
        seed_cases, count=class_count or int(sequence["class_count"]),
        stride=int(config["class_selection"]["stride"]),
    )
    present = custom_graphs(admin)
    if present:
        raise RuntimeError(f"RO4 requires an empty custom-graph boundary; found {present}")
    graph_name = f"urn:arrowmapper:validation:ro4:{seed}"
    event("generating the template", seed=seed, classes=len(cases))
    generation = admin.generate(
        name=f"ro4-template-{seed}", mapped_classes=[case.as_api_mapping() for case in cases]
    )
    turtle, _ = admin.download(str(generation["file_id"]))
    condition_graph = combined_condition_graph(
        cases, "C1", seed, template=parse_turtle(turtle),
        superclasses=source_oracle.transitive_superclasses,
    )
    event("loading the condition graph into the store", seed=seed, graph=graph_name)
    load_condition_graph(
        admin, condition_graph, graph_name, batch_size=batch_size,
        stable_blank_nodes_in_graph=stable_blank_nodes_enabled(),
    )
    context = OracleContext.from_graphs(source_oracle.graph, condition_graph)
    event("building payload pools", seed=seed, pool_size_per_kind=int(sequence["pool_size_per_kind"]))
    pools = build_pools(
        cases, source_oracle, population, context, catalogue,
        pool_size=int(sequence["pool_size_per_kind"]),
    )
    event("self-checking payloads against the validation route", seed=seed, payloads=sum(pools.sizes().values()))
    faults = self_check(pools, api.validation_status)
    return Ro4Fixture(
        seed=seed, graph_name=graph_name, cases=cases, context=context, pools=pools,
        condition_graph=condition_graph, batch_size=batch_size, self_check_faults=faults,
    )


def stable_blank_nodes_enabled() -> bool:
    """Whether the seed's graph is installed with named restrictions, so installing it again adds nothing.

    With blank restrictions, every reinstall made the store hold one more copy of every restriction;
    each copy slowed the next reinstall and made dropping the graph at the end of the seed take
    minutes. The runner turns this on for the whole of RO4 so that every study runs the same way.
    """
    return os.environ.get("ARROWMAPPER_RO4_STABLE_BLANK_NODES", "0").strip().lower() in {"1", "true", "yes"}


def reinstall_template(admin: Any, fixture: Ro4Fixture) -> int:
    """Install the same combined graph again; adding present triples changes nothing."""
    from validation.common.graph_load import load_condition_graph

    return load_condition_graph(
        admin, fixture.condition_graph, fixture.graph_name, batch_size=fixture.batch_size,
        timeout=float(os.environ.get("ARROWMAPPER_RO4_REINSTALL_TIMEOUT", "180")),
        stable_blank_nodes_in_graph=stable_blank_nodes_enabled(),
    )


def teardown_fixture(admin: Any, fixture: Ro4Fixture) -> None:
    from validation.clear_validation_graphs import clear_custom_graphs, custom_graphs

    clear_custom_graphs(admin)
    leftover = custom_graphs(admin)
    if leftover:
        raise RuntimeError(f"RO4 graph teardown left graphs behind: {leftover}")


def load_study_inputs(repo_root: Any, package_root: Any) -> tuple[Any, Any, dict[str, Any]]:
    """The pinned PCA population, its source oracle and the RO3 fault catalogue."""
    from pathlib import Path

    from validation.common.ro1 import load_population
    from validation.common.ro3 import load_catalogue

    population, source_oracle = load_population(repo_root)
    population.assert_registered_counts()
    catalogue = load_catalogue(Path(package_root) / "config" / "ro3_fault_catalogue.yaml")
    return population, source_oracle, catalogue
