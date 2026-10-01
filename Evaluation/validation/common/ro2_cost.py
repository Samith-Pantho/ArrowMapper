"""Registered KLM primitives for the RO2 guided-mapping cost study."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Operator:
    kind: str
    label: str
    seconds: float = 0.0
    removable_mental: bool = False

    def text(self) -> str:
        return f"R({self.seconds:.3f})" if self.kind == "R" else self.kind


def registered_sequence(
    *, class_keystrokes: int, field_keystrokes: Iterable[int], response_seconds: float,
    finalize_keystrokes: int = 0,
) -> list[Operator]:
    """Build the registered raw sequence, including heuristic candidates."""
    sequence = [
        Operator("M", "choose_class"),
        Operator("P", "point_class_control"),
        Operator("H", "mouse_to_keyboard"),
        *[Operator("K", "type_class_filter") for _ in range(class_keystrokes)],
        Operator("H", "keyboard_to_mouse"),
        Operator("P", "point_class_option"),
        Operator("K", "select_class"),
        Operator("R", "wait_class_mappings", max(0.0, response_seconds)),
        Operator("M", "choose_licensed_property"),
        Operator("P", "point_property_checkbox"),
        Operator("K", "select_property"),
    ]
    for index, count in enumerate(field_keystrokes, 1):
        sequence.extend(
            [
                Operator("M", f"prepare_field_{index}", removable_mental=True),
                Operator("P", f"point_field_{index}"),
                Operator("H", f"mouse_to_keyboard_field_{index}"),
                *[Operator("K", f"type_field_{index}") for _ in range(count)],
            ]
        )
    sequence.extend(
        Operator("K", "finalize_mapping") for _ in range(finalize_keystrokes)
    )
    return sequence


def apply_mental_heuristics(operators: Iterable[Operator]) -> list[Operator]:
    result: list[Operator] = []
    for operator in operators:
        if operator.kind == "M" and operator.removable_mental:
            continue
        if operator.kind == "M" and result and result[-1].kind == "M":
            continue
        result.append(operator)
    return result


def calculate_klm(
    operators: Iterable[Operator], operator_seconds: dict[str, float], *, uncertainty: float
) -> dict[str, object]:
    items = list(operators)
    counts = {kind: sum(item.kind == kind for item in items) for kind in ("K", "P", "H", "M", "R")}
    contributions = {kind: counts[kind] * float(operator_seconds.get(kind, 0.0)) for kind in ("K", "P", "H", "M")}
    response = 0.0
    mental = float(operator_seconds["M"])
    for index, item in enumerate(items):
        if item.kind != "R":
            continue
        next_kind = items[index + 1].kind if index + 1 < len(items) else None
        response += max(0.0, item.seconds - mental) if next_kind == "M" else item.seconds
    contributions["R"] = response
    predicted = sum(contributions.values())
    return {
        "counts": counts,
        "contributions_seconds": contributions,
        "predicted_seconds": predicted,
        "lower_seconds": predicted * (1.0 - uncertainty),
        "upper_seconds": predicted * (1.0 + uncertainty),
    }


def sequence_text(operators: Iterable[Operator]) -> str:
    return " ".join(item.text() for item in operators)
