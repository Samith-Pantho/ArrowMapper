"""W4: an independent generator via ROBOT's ``template`` expander.

The independent oracle used everywhere else in RO1 (``expected_restrictions``,
``expected_graph``) is a set built by ArrowMapper's own evaluation code from
the registered seed selection. An examiner can reasonably object that this
oracle shares an author with the system under test. This module builds the
*same* selection into a ROBOT template TSV -- a genuinely separate expansion
engine -- and the comparison this feeds is against ArrowMapper's own OWL
*serialisation*, not against the set ``expected_restrictions`` already
computes, so it tests something the rest of RO1 does not: whether
ArrowMapper's writer encodes a selection into OWL the same way a second,
independently implemented templating engine does.

Two constraints on the template TSV are confirmed against the pinned jar
(see ``tools.yaml``'s ``robot_commands.template`` finding), not documentation:
properties in a Manchester ``some`` expression must be given by their
``rdfs:label`` (``hasQuality``, ``participantIn``), never by CURIE or IRI;
classes may be given by CURIE. One TSV is built per seed (not per case), with
one row per equipment class and enough ``SC %`` columns for the widest case
in the registered population (3 qualities, 2 activities); a narrower case
simply leaves the extra cells blank, which ROBOT skips without emitting an
axiom for them.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from validation.common.ro1 import PCA_RDL, TemplateCase, graph_restrictions
from validation.common.ro1_tools import file_record, robot_command, run_command

QUALITY_PROPERTY_LABEL = "hasQuality"
ACTIVITY_PROPERTY_LABEL = "participantIn"


def _curie(uri: str) -> str:
    if not uri.startswith(PCA_RDL):
        raise ValueError(f"the template oracle only supports PCA RDL entities, got: {uri!r}")
    return f"rdl:{uri[len(PCA_RDL):]}"


def build_seed_template(cases: Sequence[TemplateCase]) -> str:
    """Return the TSV text for one seed's ROBOT template.

    Row 1 is the human-readable header; row 2 is the ROBOT template string
    row (``ID`` and repeated ``SC %`` columns); one data row follows per
    equipment class in ``cases``.
    """
    if not cases:
        raise ValueError("build_seed_template requires at least one case")
    max_qualities = max(len(case.qualities) for case in cases)
    max_activities = max(len(case.activities) for case in cases)
    if max_qualities < 1 or max_activities < 1:
        raise ValueError("every registered case must select at least one quality and one activity")

    label_row = (
        ["ID"]
        + [f"quality_restriction_{index + 1}" for index in range(max_qualities)]
        + [f"activity_restriction_{index + 1}" for index in range(max_activities)]
    )
    type_row = ["ID"] + ["SC %"] * (max_qualities + max_activities)
    lines = ["\t".join(label_row), "\t".join(type_row)]
    for case in cases:
        row = [_curie(case.class_uri)]
        for index in range(max_qualities):
            if index < len(case.qualities):
                row.append(f"({QUALITY_PROPERTY_LABEL} some {_curie(case.qualities[index].uri)})")
            else:
                row.append("")
        for index in range(max_activities):
            if index < len(case.activities):
                row.append(f"({ACTIVITY_PROPERTY_LABEL} some {_curie(case.activities[index].uri)})")
            else:
                row.append("")
        lines.append("\t".join(row))
    return "\n".join(lines) + "\n"


def run_template_for_seed(
    *,
    seed: int,
    cases: Sequence[TemplateCase],
    pinned_merged: Path,
    output_dir: Path,
    timeout: float = 300.0,
) -> dict[str, Any]:
    """Build the seed's TSV and expand it through ``robot template`` once.

    ``pinned_merged`` must be the five pinned reference ontologies merged
    without the generated module, so ROBOT can resolve ``hasQuality`` and
    ``participantIn`` by their registered ``rdfs:label``.
    """
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT is not configured"}
    output_dir.mkdir(parents=True, exist_ok=True)
    template_path = output_dir / f"seed-{seed:02d}-template.tsv"
    template_path.write_text(build_seed_template(cases), encoding="utf-8", newline="\n")
    output_path = output_dir / f"seed-{seed:02d}-expanded.ttl"
    result = run_command(
        [
            *command,
            "template",
            "--input",
            str(pinned_merged.resolve()),
            "--prefix",
            f"rdl: {PCA_RDL}",
            "--template",
            str(template_path.resolve()),
            "--output",
            str(output_path.resolve()),
        ],
        cwd=output_dir,
        timeout=timeout,
    )
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "complete"
    else:
        status = "tool_error"
    return {
        "status": status,
        "template": file_record(template_path),
        "output": file_record(output_path) if status == "complete" else None,
        "detail": (result["stderr"] or result["stdout"])[-2000:] if status != "complete" else None,
    }


def compare_case_against_template(case: TemplateCase, actual_graph: Any, template_graph: Any) -> dict[str, Any]:
    """Compare ArrowMapper's own graph against ROBOT template's expansion.

    Both sides are reduced to the reachable restriction subgraph for the
    case's class -- the set of (property, filler) pairs ``graph_restrictions``
    extracts -- rather than a raw graph isomorphism after stripping
    declarations. Because the registered grammar is exactly one
    ``rdfs:subClassOf``-to-blank-``owl:Restriction`` axiom per pair, the two
    are equivalent: with identical pair sets the only possible difference
    between the reachable subgraphs is blank-node labelling, which carries no
    semantic content (this normalisation is registered in
    preregistration.yaml under ``w4_template_oracle_normalisation``).
    """
    actual = graph_restrictions(actual_graph, case.class_uri)
    templated = graph_restrictions(template_graph, case.class_uri)
    return {
        "case_id": case.case_id,
        "seed": case.seed,
        "class_uri": case.class_uri,
        "isomorphic": actual == templated,
        "actual_count": len(actual),
        "templated_count": len(templated),
        "missing_from_template": sorted(list(item) for item in actual - templated),
        "missing_from_actual": sorted(list(item) for item in templated - actual),
    }
