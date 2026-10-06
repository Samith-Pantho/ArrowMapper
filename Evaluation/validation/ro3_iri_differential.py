#!/usr/bin/env python3
"""High-volume string differential for the RFC 3987 validation layer."""

from __future__ import annotations

import os
import random
import string
import sys
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

from rdflib import Graph, Literal
from rdflib.namespace import RDF

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.run_log import Progress, event
from validation.common.evidence import write_evidence
from validation.common.ro1 import build_registered_cases, load_population, registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro3 import (
    LAYERS,
    clean_document,
    expand_grammar,
    load_catalogue,
    reduce_to_fixpoint,
    string_reductions,
    triage_disagreement,
)
from validation.common.ro3_oracle import is_rfc3987_iri
from validation.common.ro3_shacl import EX, generated_shapes


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
MAX_REDUCED_PER_CLASS = 10
REDUCTION_BUDGET = 150
# McKeeman level one is intentionally unrestricted ASCII, including the six
# whitespace characters at the end of ``string.printable``. Excluding them
# previously made controls such as a trailing newline unreachable.
LEVEL_ONE_ALPHABET = string.printable


def model_conforming_iris(seeds: Sequence[int]) -> list[str]:
    """Return every non-sentinel IRI-valued field of the main study's clean documents.

    Level seven is the registered highest-quality level: strings that conform to
    the model because the study's own templates produced them. The order is the
    order of the cases, so the first N values are the same on every run.
    """
    population, source_oracle = load_population(REPO_ROOT)
    values: list[str] = []
    for case in build_registered_cases(population, seeds):
        document = clean_document(case, source_oracle)
        for section in document["sections"]:
            values.append(str(section["pcaClass"]["pcaUri"]))
            for row in section["qualities"] + section["activities"]:
                values.extend(
                    str(row[field]) for field in ("pcaUri", "internalUri", "uom")
                    if row.get(field) and row[field] != "-"
                )
    return values


def nearby_case(value: str, rng: random.Random, operation: str) -> str:
    """Return a McKeeman-style nearby string: one character deleted, inserted or substituted."""
    position = rng.randrange(len(value))
    alphabet = LEVEL_ONE_ALPHABET
    if operation == "delete":
        return value[:position] + value[position + 1 :]
    if operation == "insert":
        return value[:position] + rng.choice(alphabet) + value[position:]
    if operation == "substitute":
        replacement = rng.choice([character for character in alphabet if character != value[position]])
        return value[:position] + replacement + value[position + 1 :]
    raise ValueError(f"unsupported nearby operation: {operation}")


def generated_strings(
    level: int, count: int, seed: int, grammar: Mapping[str, Any],
    corpus: Sequence[str] = (),
) -> Iterator[str]:
    """Yield ``count`` strings for one McKeeman level, then one nearby case per ``nearby_every``.

    The nearby cases are in addition to the ``count`` base strings, so no base
    string is displaced by a mutant. Level three is expanded from the registered
    weighted grammar and levels one and two from the registered alphabets.
    """
    rng = random.Random(seed ^ (level * 0x9E3779B1))
    schemes = tuple(grammar["schemes"])
    hosts = tuple(grammar["hosts"])
    segments = tuple(grammar["segments"])
    delimiters = tuple(grammar["delimiters"])
    nearby_every = int(grammar["nearby_every"])
    operations = tuple(grammar["nearby_operations"])
    for index in range(count):
        if level == 1:
            value = "".join(
                rng.choice(LEVEL_ONE_ALPHABET)
                for _ in range(rng.randint(0, int(grammar["level_one_max_length"])))
            )
        elif level == 2:
            pieces = schemes + hosts + segments + delimiters
            value = "".join(rng.choice(pieces) for _ in range(rng.randint(1, int(grammar["level_two_max_pieces"]))))
        elif level == 3:
            value = expand_grammar(grammar["level_three_grammar"], grammar["level_three_grammar"]["start"], rng)
        elif level == 7:
            if not corpus:
                raise ValueError("level seven needs the model-conforming corpus")
            value = corpus[index % len(corpus)]
        else:
            raise ValueError(f"unsupported IRI generation level: {level}")
        yield value
        if index % nearby_every == nearby_every - 1 and value:
            yield nearby_case(value, rng, operations[(index // nearby_every) % len(operations)])


def classify_iri_disagreement(
    value: str, oracle: bool, production: bool, shacl: bool, sentinels: set[str]
) -> str:
    """Attribute one disagreement, setting the registered sentinel policy apart.

    Layer 2 skips the sentinels by design, so production accepting one that the
    oracle rejects is a registered policy and not a defect. It is counted and
    shown, never hidden. Every other disagreement is attributed among the three
    verdicts.
    """
    if value in sentinels and production and not oracle:
        return "registered_policy_exemption"
    return triage_disagreement(oracle, production, shacl)


def _document(values: list[str], batch: int) -> dict[str, Any]:
    return {
        "document_id": f"ro3-iri-{batch}",
        "sections": [{
            "id": f"iri-section-{batch}", "pcaClass": None, "activities": [],
            "qualities": [
                {
                    "id": f"iri-{batch}-{index}", "pcaName": "IRI differential", "pcaUri": "-",
                    "uom": "-", "internalName": "value", "internalUri": value,
                    "internalUnit": "unit", "dataType": "xsd:string",
                }
                for index, value in enumerate(values)
            ],
        }],
    }


def shacl_pattern_verdicts(values: Sequence[str], catalogue: Mapping[str, Any]) -> list[bool]:
    """Evaluate the shapes' IRI envelope with the pinned SHACL engine, once for the whole batch.

    The pattern is the one in the generated shapes graph, not a copy of it, and
    it is evaluated by pyshacl's XPath-flavour regular expressions, so the
    differential tests the dialect the shape is written in.
    """
    try:
        from pyshacl import validate
    except ImportError as exc:  # pragma: no cover - environment guard
        raise RuntimeError("pyshacl is required for the RO3 IRI differential") from exc
    from rdflib import URIRef
    from rdflib.namespace import SH

    data = Graph()
    nodes = []
    for index, value in enumerate(values):
        node = URIRef(f"urn:arrowmapper:validation:ro3:iri:{index}")
        data.add((node, RDF.type, EX.IriField))
        data.add((node, EX.value, Literal(value)))
        nodes.append(node)
    _, report, _ = validate(
        data, shacl_graph=generated_shapes(catalogue), inference="none", abort_on_first=False,
        meta_shacl=False, advanced=True,
    )
    failing = {report.value(result, SH.focusNode) for result in report.subjects(RDF.type, SH.ValidationResult)}
    return [node not in failing for node in nodes]


def execute() -> tuple[dict[str, Any], str]:
    catalogue = load_catalogue(CATALOGUE_PATH)
    registered = int(catalogue["sampling"]["iri_differential_per_level"])
    count = int(os.environ.get("ARROWMAPPER_RO3_IRI_CASES_PER_LEVEL", registered))
    sentinels = set(catalogue["sampling"]["sentinel_values"])
    grammar = catalogue["iri_generation"]
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro3")
    client = Ro1ApiClient.from_environment()
    client.login_fixture_user()
    levels = (1, 2, 3, 7)
    corpus = model_conforming_iris(seeds)
    summaries: dict[str, Any] = {}
    disagreements: list[dict[str, Any]] = []
    robustness: list[dict[str, Any]] = []
    batch_serial = 0

    def production_verdict(value: str) -> bool | None:
        nonlocal batch_serial
        batch_serial += 1
        response = client._api_request(
            "POST", "/api/v1/validation/validate", json=_document([value], batch_serial)
        )
        if response.status_code != 200:
            return None
        payload = response.json()
        if not all(layer in payload for layer in LAYERS):
            return None
        return not payload["iri_syntax"].get("violations")

    for level in levels:
        values = list(generated_strings(level, count, seeds[(level - 1) % len(seeds)], grammar, corpus))
        production: dict[int, bool] = {}
        sent = Progress(f"IRI level {level}: strings sent to the validation route", len(values))
        for start in range(0, len(values), 50):
            batch = values[start : start + 50]
            sent.step(len(batch))
            serial = batch_serial
            batch_serial += 1
            response = client._api_request("POST", "/api/v1/validation/validate", json=_document(batch, serial))
            payload: Mapping[str, Any] = {}
            if response.status_code == 200:
                try:
                    payload = response.json()
                except ValueError:
                    payload = {}
            # A crash or a response without the four layers is a robustness
            # finding, recorded before any comparison; it never becomes fifty
            # strings that production appears to have accepted.
            if response.status_code != 200 or not all(layer in payload for layer in LAYERS):
                robustness.append({
                    "level": level, "batch_start": start, "http_status": response.status_code,
                    "four_layers_present": bool(payload) and all(layer in payload for layer in LAYERS),
                })
                continue
            invalid_ids = {
                str(item.get("row_id", "")) for item in payload["iri_syntax"].get("violations", [])
            }
            for offset, _ in enumerate(batch):
                production[start + offset] = f"iri-{serial}-{offset}" not in invalid_ids

        event(f"IRI level {level}: evaluating the SHACL pattern on {len(values)} strings")
        shacl_verdicts = shacl_pattern_verdicts(values, catalogue)
        agree = shacl_agree = exempt = 0
        reduced: dict[str, int] = {}
        for index, value in enumerate(values):
            oracle = is_rfc3987_iri(value)
            actual = production.get(index)
            shacl = shacl_verdicts[index]
            if actual is None:
                continue
            agree += actual == oracle
            shacl_agree += shacl == oracle
            if actual == oracle and shacl == oracle:
                continue
            classification = classify_iri_disagreement(value, oracle, actual, shacl, sentinels)
            exempt += classification == "registered_policy_exemption"
            record: dict[str, Any] = {
                "level": level, "index": index, "value": value, "oracle_valid": oracle,
                "production_valid": actual, "shacl_valid": shacl, "classification": classification,
                "minimal_reproducer": None, "reduction": None,
            }
            if classification != "registered_policy_exemption" and reduced.get(classification, 0) < MAX_REDUCED_PER_CLASS:
                def still_disagrees(candidate: str, wanted: str = classification) -> bool:
                    if candidate in sentinels:
                        return False
                    seen = production_verdict(candidate)
                    if seen is None:
                        return False
                    return triage_disagreement(
                        is_rfc3987_iri(candidate), seen, shacl_pattern_verdicts([candidate], catalogue)[0]
                    ) == wanted

                smallest, summary = reduce_to_fixpoint(
                    value, string_reductions(), still_disagrees, max_evaluations=REDUCTION_BUDGET
                )
                record["minimal_reproducer"] = smallest
                record["reduction"] = summary
                reduced[classification] = reduced.get(classification, 0) + 1
            disagreements.append(record)
        observed = len(production)
        summaries[str(level)] = {
            "generated": len(values), "production_observed": observed,
            "production_oracle_agreement": agree / observed if observed else 1.0,
            "shacl_oracle_agreement": shacl_agree / observed if observed else 1.0,
            "disagreements": sum(item["level"] == level for item in disagreements),
            "registered_policy_exemptions": exempt,
        }

    by_class: dict[str, int] = {}
    for item in disagreements:
        by_class[item["classification"]] = by_class.get(item["classification"], 0) + 1
    production_defects = by_class.get("production_defect", 0)
    open_questions = by_class.get("unregistered_policy_question", 0)
    complete = (
        count >= registered and not robustness
        and all(item["production_observed"] == item["generated"] for item in summaries.values())
    )
    if production_defects or robustness:
        verdict = "not_supported"
    elif open_questions or not complete:
        verdict = "pending" if not complete else "partially_supported"
    else:
        verdict = "supported"
    metrics = {
        "registered_cases_per_level": registered, "executed_cases_per_level": count,
        "levels": summaries, "production_defects": production_defects,
        "shacl_encoding_differences": by_class.get("shacl_encoding_difference", 0),
        "oracle_defects": by_class.get("oracle_defect", 0),
        "unregistered_policy_questions": open_questions,
        "registered_policy_exemptions": by_class.get("registered_policy_exemption", 0),
        "robustness_findings": len(robustness),
        "level_seven_corpus_size": len(corpus),
    }
    write_evidence(
        OUTPUT_ROOT / "iri_differential.json", study_id="E-RO3",
        observations={"disagreements": disagreements, "robustness_findings": robustness},
        metrics=metrics, verdict_value=verdict, seeds=seeds,
        limitations=[
            "Levels four to six have no IRI analogue because an IRI has no type system, static semantics, or runtime behaviour.",
            "The SHACL verdict is the pinned engine's evaluation of the generated shapes' lexical envelope; the recursive recogniser is the specification oracle.",
            "Empty and '-' are skipped by layer 2 by design and are reported as registered policy exemptions.",
        ],
    )
    return metrics, verdict


def main() -> int:
    metrics, verdict = execute()
    print(
        f"RO3 IRI differential: verdict={verdict}, production defects={metrics['production_defects']}, "
        f"policy exemptions={metrics['registered_policy_exemptions']}"
    )
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro3_iri_differential", main))
