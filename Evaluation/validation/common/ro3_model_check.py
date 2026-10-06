"""Independent enumeration of the RO3 tier B model.

The generator in ``common.ro3`` searches assignments with ``itertools.product``.
This module answers the same question a different way, with a backtracking
search over pairwise constraints and its own copy of the row and field table, and
it imports nothing from ``common.ro3``. The study uses it as the required set
that executed combinations are checked against, so an enumerator that is wrong
in the generator cannot certify itself.

A combination is one operator or none from each layer. It is valid when the
selected operators can be given targets, a (row type, field) each, that satisfy
the four registered constraints:

* c1 -- at most one fault per field of a row;
* c2 -- an IRI fault excludes an existence or applicability fault on the same field;
* c3 -- a whole-row fault excludes any other fault on the same row;
* c4 -- an operator is only placed on a row type it applies to.
"""

from __future__ import annotations

import itertools
from typing import Any, Iterable, Mapping, Sequence

LAYER_ORDER = ("completeness", "iri_syntax", "term_existence", "applicability")
CONSTRAINTS = ("c1", "c2", "c3", "c4")
FIELDS_OF: dict[str, frozenset[str]] = {
    "quality": frozenset({"internalName", "internalUri", "internalUnit", "dataType", "pcaUri", "uom", "row"}),
    "activity": frozenset({"internalName", "internalUri", "returnType", "pcaUri", "row"}),
    "section": frozenset({"pcaUri"}),
}


def _targets(operator: Mapping[str, Any]) -> list[tuple[str, str]]:
    return [
        (row, field)
        for row in ("quality", "activity", "section")
        for field in operator["fields"]
        if field in FIELDS_OF[row]
    ]


def _pair_allowed(
    left: tuple[Mapping[str, Any], str, str], right: tuple[Mapping[str, Any], str, str],
    active: frozenset[str],
) -> bool:
    (op_a, row_a, field_a), (op_b, row_b, field_b) = left, right
    same_row = row_a == row_b
    same_field = same_row and field_a == field_b
    if "c1" in active and same_field:
        return False
    layers = {op_a["layer"], op_b["layer"]}
    if (
        "c2" in active and same_field and "iri_syntax" in layers
        and layers & {"term_existence", "applicability"}
    ):
        return False
    if "c3" in active and same_row and "row" in (field_a, field_b):
        return False
    return True


def _feasible(selected: Sequence[Mapping[str, Any]], active: frozenset[str]) -> bool:
    options = []
    for operator in selected:
        choices = [
            (operator, row, field) for row, field in _targets(operator)
            if "c4" not in active or row in operator["rows"]
        ]
        if not choices:
            return False
        options.append(choices)

    def place(index: int, chosen: list) -> bool:
        if index == len(options):
            return True
        for candidate in options[index]:
            if all(_pair_allowed(candidate, other, active) for other in chosen):
                if place(index + 1, chosen + [candidate]):
                    return True
        return False

    return place(0, [])


def valid_combinations(
    catalogue: Mapping[str, Any], dropped: Iterable[str] = ()
) -> set[frozenset[str]]:
    """Return the valid combinations as sets of operator ids, ignoring any ``dropped`` constraints."""
    active = frozenset(CONSTRAINTS) - frozenset(dropped)
    by_layer = {layer: [item for item in catalogue["operators"] if item["layer"] == layer] for layer in LAYER_ORDER}
    result: set[frozenset[str]] = set()
    for picks in itertools.product(*([None, *by_layer[layer]] for layer in LAYER_ORDER)):
        selected = [item for item in picks if item is not None]
        if selected and _feasible(selected, active):
            result.add(frozenset(item["id"] for item in selected))
    return result


def exclusions_by_constraint(catalogue: Mapping[str, Any]) -> dict[str, int]:
    """Count the combinations each constraint is the sole reason for excluding.

    A combination is counted against a constraint when it is excluded with every
    constraint active and valid once that one constraint alone is dropped. A
    constraint another one already implies therefore counts zero, which is what
    it should say: c2 never excludes a combination c1 does not.
    """
    valid = valid_combinations(catalogue)
    return {
        name: len(valid_combinations(catalogue, [name]) - valid)
        for name in CONSTRAINTS
    }
