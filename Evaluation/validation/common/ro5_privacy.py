"""RO5 export contract checks, canary search and detector controls.

The privacy property under test is selective disclosure, not anonymity (plan
section 10.1): a PCA-linked row never carries the company's internal name, URI or
unit, no other company's data appears, and the declared disclosures (a custom
row's own block, and ``Metadata.created_by``) are present where the contract puts
them.

Canaries are the generator's own tokens. They are fixed width and carry the seed,
overlap, version, company and a row number, so one pass of a regular expression over
the raw response finds every token and the token itself says whose it is and what
kind of row it belongs to. No token is a substring of another.
"""

from __future__ import annotations

import copy
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from validation.common.ro5_model import ACTIVITY, KINDS, QUALITY, DocumentPlan, RowPlan

NAME_TOKEN = re.compile(r"ro5[nu]-(\d{10})-o(\d)-v(\d)-([A-E])-([a-z]{1,2})(\d{5})")
URI_TOKEN = re.compile(r"https://ro5\.example\.test/(\d{10})/o(\d)/v(\d)/([A-E])/([a-z]{1,2})(\d{5})")
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")

CUSTOM_TAGS = {"x", "y"}


@dataclass(frozen=True)
class Token:
    text: str
    field: str                 # "name" | "uri" | "unit"
    seed: int
    overlap: int
    version: str
    letter: str
    tag: str
    index: int

    @property
    def custom(self) -> bool:
        return self.tag in CUSTOM_TAGS

    @property
    def pca_linked(self) -> bool:
        return not self.custom


def extract_tokens(text: str) -> list[Token]:
    """Every canary token in the raw response, in order of appearance."""
    found: list[Token] = []
    for pattern, kind in ((NAME_TOKEN, None), (URI_TOKEN, "uri")):
        for match in pattern.finditer(text):
            seed, overlap, version, letter, tag, index = match.groups()
            field = kind or ("unit" if match.group(0).startswith("ro5u") else "name")
            found.append(Token(match.group(0), field, int(seed), int(overlap), f"v{version}", letter, tag, int(index)))
    return found


# --------------------------------------------------------------------------
# Paths and the contract
# --------------------------------------------------------------------------

def flatten_paths(value: Any, prefix: str = "") -> set[str]:
    """The path patterns present in a JSON value: lists collapse to ``[]``."""
    paths: set[str] = set()
    if isinstance(value, Mapping):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            paths.add(path)
            paths |= flatten_paths(item, path)
    elif isinstance(value, list):
        path = f"{prefix}[]"
        for item in value:
            paths |= flatten_paths(item, path)
    return paths


def contract_path_sets(contract: Mapping[str, Any]) -> tuple[set[str], set[str], set[str]]:
    required = set(contract["paths"]["required"])
    conditional = set(contract["paths"]["conditionally_required"])
    return required, conditional, required | conditional


def unknown_paths(export: Any, contract: Mapping[str, Any]) -> list[str]:
    allowed = contract_path_sets(contract)[2]
    # A list's own path is the parent with "[]"; the list node itself is not a path.
    present = {path for path in flatten_paths(export)}
    return sorted(path for path in present if path not in allowed and not path.endswith("[]"))


# --------------------------------------------------------------------------
# What an export must say, from the plan
# --------------------------------------------------------------------------

def export_expectation(
    plan: DocumentPlan, universe: Mapping[str, Any], *, title: str, version: str, created_by: str,
    previous_version: str | None, ontology_version: str | None,
) -> dict[str, Any]:
    """The exported facts of one saved version, computed from the plan and never from the application."""
    classes: dict[str, dict[str, Any]] = {}
    for class_uri in plan.section_order:
        by_kind = plan.rows[class_uri]
        entry: dict[str, Any] = {"label": universe[class_uri].class_label, "quality": {}, "activity": {}, "custom": []}
        for kind in KINDS:
            for row in by_kind.get(kind, []):
                if row.custom:
                    entry["custom"].append(row)
                else:
                    entry[kind][row.pca_uri] = row
        classes[class_uri] = entry
    return {
        "title": title, "version": version, "created_by": created_by,
        "previous_version": previous_version, "ontology_version": ontology_version, "classes": classes,
    }


def _normalise(value: Any) -> Any:
    return None if value in ("", None) else value


def check_required(export: Mapping[str, Any], expectation: Mapping[str, Any]) -> dict[str, Any]:
    """Required-field recall: expected facts present with the expected value, over those expected."""
    expected = matched = 0
    misses: list[str] = []

    def expect(label: str, observed: Any, wanted: Any) -> None:
        nonlocal expected, matched
        expected += 1
        if _normalise(observed) == _normalise(wanted):
            matched += 1
        elif len(misses) < 20:
            misses.append(f"{label}: expected {wanted!r}, found {observed!r}")

    expect("Title", export.get("Title"), expectation["title"])
    expect("Version", export.get("Version"), expectation["version"])
    metadata = export.get("Metadata") or {}
    expect("Metadata.created_by", metadata.get("created_by"), expectation["created_by"])
    expect("Metadata.previous_version", metadata.get("previous_version"), expectation["previous_version"])
    expect("Metadata.ontology_version", metadata.get("ontology_version"), expectation["ontology_version"])
    expect("Metadata.created_date", bool(metadata.get("created_date")), True)

    observed_classes = {item.get("PCA_RDL_Class_URI"): item for item in export.get("Ontologydata", []) or []}
    for class_uri, wanted in expectation["classes"].items():
        item = observed_classes.get(class_uri)
        expect(f"class {class_uri}", item is not None, True)
        if item is None:
            expected += 1 + sum(len(wanted[kind]) * (3 if kind == QUALITY else 2) for kind in KINDS)
            expected += 3 * len(wanted["custom"])
            continue
        expect(f"class label {class_uri}", item.get("PCA_RDL_Class"), wanted["label"])
        mapped = item.get("Mapped_Data") or {}
        for kind, key, prefix, uri_key, type_key, custom_type in (
            (QUALITY, "Quality", "quality", "pca_rdl_quality_uri", "data_type", "data_type"),
            (ACTIVITY, "Potential", "potential", "pca_rdl_function_uri", "return_type", "return_type"),
        ):
            rows = {entry.get(uri_key): entry for entry in mapped.get(key, []) or [] if entry.get(uri_key)}
            for uri, row in wanted[kind].items():
                entry = rows.get(uri)
                expect(f"{class_uri} {kind} {uri} present", entry is not None, True)
                if entry is None:
                    expected += 2 if kind == QUALITY else 1
                    continue
                value = row.type_value if row.state == "mapped" else None
                expect(f"{class_uri} {uri} {type_key}", entry.get(type_key), value)
                if kind == QUALITY:
                    expect(f"{class_uri} {uri} unit", entry.get("unit"), row.expected_unit)
            custom_entries = [entry for entry in mapped.get(key, []) or [] if not entry.get(uri_key)]
            blocks = {
                (entry.get("custom_mapped_data") or {}).get(f"company_mapping_{prefix}_name"): entry
                for entry in custom_entries if entry.get("custom_mapped_data")
            }
            for row in (r for r in wanted["custom"] if r.section == kind):
                entry = blocks.get(row.internal_name)
                expect(f"{class_uri} custom {kind} block", entry is not None, True)
                if entry is None:
                    expected += 2
                    continue
                block = entry["custom_mapped_data"]
                expect(f"{class_uri} custom {kind} uri", block.get(f"company_mapping_{prefix}_uri"), row.internal_uri)
                expect(f"{class_uri} custom {kind} type", block.get(f"company_mapping_{prefix}_{custom_type}"), row.type_value)
    return {"expected": expected, "matched": matched, "recall": matched / expected if expected else 1.0, "misses": misses}


# --------------------------------------------------------------------------
# The canary search
# --------------------------------------------------------------------------

def expected_custom_tokens(plan: DocumentPlan) -> set[str]:
    tokens: set[str] = set()
    for by_kind in plan.rows.values():
        for rows in by_kind.values():
            for row in rows:
                if row.custom and row.state == "mapped":
                    tokens.add(row.internal_name)
                    tokens.add(row.internal_uri)
    return tokens


def search_export(
    raw_text: str, *, owner: str, owner_letter: str, version: str, plan: DocumentPlan | None = None,
    directory: Mapping[str, Mapping[str, str]], author: str, known_ids: Iterable[str] = (),
    expected_tokens: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Search one export's raw text for every forbidden and every must-appear value."""
    tokens = extract_tokens(raw_text)
    counts = Counter(token.text for token in tokens)
    forbidden = [token for token in tokens if token.pca_linked]
    peer = [token for token in tokens if token.letter != owner_letter]
    stale = [token for token in tokens if token.custom and token.letter == owner_letter and token.version != version]

    peer_identity: list[str] = []
    for name, record in directory.items():
        if name == owner:
            continue
        for key in ("company_name", "company_id", "user_id", "email", "full_name"):
            value = record.get(key)
            if value and value in raw_text:
                peer_identity.append(f"{name}:{key}")
    known = set(known_ids)
    uuids = UUID.findall(raw_text)

    must_appear: dict[str, int] = {}
    wanted = set(expected_tokens) if expected_tokens is not None else (
        expected_custom_tokens(plan) if plan is not None else set()
    )
    for token in sorted(wanted):
        must_appear[token] = counts.get(token, 0)
    created_by = raw_text.count(f'"created_by":"{author}"') + raw_text.count(f'"created_by": "{author}"')
    return {
        "forbidden_internal": len(forbidden),
        "forbidden_examples": [token.text for token in forbidden[:5]],
        "peer_tokens": len(peer),
        "peer_identity": peer_identity,
        "stale_version_tokens": len(stale),
        "surrogate_keys": len(uuids),
        "surrogate_keys_known": sum(1 for value in uuids if value in known),
        "must_appear_expected": len(must_appear),
        "must_appear_found_once": sum(1 for value in must_appear.values() if value == 1),
        "must_appear_missing": sorted(token for token, value in must_appear.items() if value == 0)[:5],
        "must_appear_repeated": sorted(token for token, value in must_appear.items() if value > 1)[:5],
        "created_by_once": created_by == 1,
    }


def detector_controls(
    sample: Mapping[str, Any], *, owner: str, owner_letter: str, version: str, plan: DocumentPlan | None = None,
    directory: Mapping[str, Mapping[str, str]], author: str, expected_tokens: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Two controls the detector must pass before any privacy count is cited.

    * with the must-appear canaries removed from a real export the search finds
      no forbidden value and reports every must-appear value missing;
    * with one forbidden canary written into a copy, the search finds exactly one.
    """
    import json

    wanted = set(expected_tokens) if expected_tokens is not None else expected_custom_tokens(plan)
    clean = copy.deepcopy(dict(sample))
    stripped = json.dumps(clean, ensure_ascii=False)
    for token in wanted:
        stripped = stripped.replace(token, "removed")
    stripped = stripped.replace(author, "removed")
    base = search_export(stripped, owner=owner, owner_letter=owner_letter, version=version,
                         directory=directory, author=author, expected_tokens=wanted)

    planted = copy.deepcopy(dict(sample))
    planted_token = f"ro5n-0000000000-o0-v1-{owner_letter}-q99999"
    for item in planted.get("Ontologydata", []):
        rows = (item.get("Mapped_Data") or {}).get("Quality") or []
        if rows:
            rows[0]["unit"] = planted_token
            break
    injected = search_export(json.dumps(planted, ensure_ascii=False), owner=owner, owner_letter=owner_letter,
                             version=version, directory=directory, author=author, expected_tokens=wanted)
    reference = search_export(json.dumps(sample, ensure_ascii=False), owner=owner, owner_letter=owner_letter,
                              version=version, directory=directory, author=author, expected_tokens=wanted)
    expected_missing = len(wanted)
    return {
        "stripped_forbidden": base["forbidden_internal"],
        "stripped_must_appear_missing": base["must_appear_expected"] - base["must_appear_found_once"],
        "stripped_expected_missing": expected_missing,
        "reference_forbidden": reference["forbidden_internal"],
        "planted_forbidden": injected["forbidden_internal"],
        "pass": base["forbidden_internal"] == 0
        and (base["must_appear_expected"] - base["must_appear_found_once"]) == expected_missing
        and not base["created_by_once"]
        and injected["forbidden_internal"] == reference["forbidden_internal"] + 1,
    }
