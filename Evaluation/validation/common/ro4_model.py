"""Independent RO4 model: operations, expected effects, invariants and reduction.

This module contains no imports from ``backend.app`` and performs no I/O. It is
the oracle the RO4 studies compare the deployed application and its PostgreSQL
database against. Everything here is a pure function of its arguments, so the
same predicates run live after every operation, are re-run offline over the
recorded steps by ``ro4_invariants.py``, and are unit-tested without a stack.

Vocabulary (see planning/ArrowMapper_Final_Evaluation_Revision_Plan.md, section 9):

* a *view* is the registered field set a version is compared over;
* a *snapshot* is what the direct database reader saw for one document;
* an *expected record* is what the model says that snapshot must be;
* an *operation* is one generated step, replayable from its three numbers.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Sequence

INVARIANT_IDS = tuple(f"I{number:02d}" for number in range(1, 15))
GATE_ACCEPTED = frozenset({"pass", "warning"})
GATE_REFUSED_STATUS = {"error": 422, "incomplete": 503}
AUDIT_SUCCESS = "DOCUMENT_UPDATE|success"
AUDIT_ERROR = "DOCUMENT_UPDATE|error"
AUDIT_REJECTED = "DOCUMENT_SAVE_REJECTED|error"
AUDIT_CREATE = "DOCUMENT_CREATE|success"
AUDIT_DELETE = "DOCUMENT_DELETE|success"
QUALITY_FIELDS = ("pca_name", "pca_uri", "unit", "internal_name", "internal_uri", "internal_unit", "data_type")
ACTIVITY_FIELDS = ("pca_name", "pca_uri", "internal_name", "internal_uri", "return_type")

NEEDS_DOCUMENT = frozenset({
    "save_pass", "save_warning", "attempt_error", "attempt_malformed", "attempt_legacy",
    "force_constraint_failure", "attempt_unavailable", "concurrent_pair", "archive",
    "retrieve_version",
})


# --------------------------------------------------------------------------
# The registered field set
# --------------------------------------------------------------------------

def _strip_or_none(value: Any) -> str | None:
    text = "" if value is None else str(value).strip()
    return text or None


def _value_or_none(value: Any) -> str | None:
    return value if value else None


def stored_view(content_json: Mapping[str, Any]) -> dict[str, Any]:
    """What the application *should* keep of a submitted document.

    The application does not store content verbatim. It decomposes it into
    relational rows and rebuilds it on every read, so recovery is judged over the
    fields it keeps, and the fields it drops are registered by name rather than
    treated as losses. A section with no ``classUri`` is skipped by persistence,
    which is why a legacy-shaped payload stores no rows at all.
    """
    classes: list[dict[str, Any]] = []
    for section in content_json.get("sections") or []:
        class_data = section.get("pcaClass") or {}
        class_uri = class_data.get("classUri") if isinstance(class_data, dict) else None
        if not class_uri:
            continue
        class_label = class_data.get("classLabel") if isinstance(class_data, dict) else None
        qualities = []
        for row in section.get("qualities") or []:
            uri = _strip_or_none(row.get("pcaUri"))
            name = (row.get("pcaName") or "").strip()
            internal_name = _strip_or_none(row.get("internalName"))
            named = internal_name is not None
            qualities.append({
                "pca_name": "-" if uri is None else (name or uri),
                "pca_uri": uri,
                "unit": _value_or_none(row.get("uomSymbol") or row.get("uom")),
                "internal_name": internal_name,
                "internal_uri": _value_or_none(row.get("internalUri")) if named else None,
                "internal_unit": _value_or_none(row.get("internalUnit")) if named else None,
                "data_type": _value_or_none(row.get("dataType")) if named else None,
            })
        activities = []
        for row in section.get("activities") or []:
            uri = _strip_or_none(row.get("pcaUri"))
            name = (row.get("pcaName") or "").strip()
            internal_name = _strip_or_none(row.get("internalName"))
            named = internal_name is not None
            activities.append({
                "pca_name": "-" if uri is None else (name or uri),
                "pca_uri": uri,
                "internal_name": internal_name,
                "internal_uri": _value_or_none(row.get("internalUri")) if named else None,
                "return_type": _value_or_none(row.get("returnType")) if named else None,
            })
        classes.append({
            "class_uri": class_uri,
            "class_label": class_label or class_uri,
            "qualities": qualities,
            "activities": activities,
        })
    return {"classes": classes}


def recovered_view(version_content: Mapping[str, Any]) -> dict[str, Any]:
    """Read a rebuilt version (the application's canonical form) into the same view."""
    classes: list[dict[str, Any]] = []
    for item in version_content.get("Ontologydata") or []:
        mapped = item.get("Mapped_Data") or {}
        qualities = []
        for row in mapped.get("Quality") or []:
            company = (row.get("company_mapping_quality") or [{}])
            company = company[0] if company else {}
            qualities.append({
                "pca_name": row.get("pca_rdl_quality_name"),
                "pca_uri": row.get("pca_rdl_quality_uri"),
                "unit": row.get("unit"),
                "internal_name": company.get("company_mapping_quality_name"),
                "internal_uri": company.get("company_mapping_quality_uri"),
                "internal_unit": company.get("company_mapping_quality_unit"),
                "data_type": company.get("company_mapping_quality_data_type"),
            })
        activities = []
        for row in mapped.get("Activities") or mapped.get("Potential") or []:
            company = (row.get("company_mapping_potential") or [{}])
            company = company[0] if company else {}
            activities.append({
                "pca_name": row.get("pca_rdl_function_name"),
                "pca_uri": row.get("pca_rdl_function_uri"),
                "internal_name": company.get("company_mapping_potential_name"),
                "internal_uri": company.get("company_mapping_potential_uri"),
                "return_type": company.get("company_mapping_potential_return_type"),
            })
        classes.append({
            "class_uri": item.get("PCA_RDL_Class_URI"),
            "class_label": item.get("PCA_RDL_Class"),
            "qualities": qualities,
            "activities": activities,
        })
    return {"classes": classes}


def _row_key(row: Mapping[str, Any], fields: Sequence[str]) -> str:
    return json.dumps([row.get(name) for name in fields], ensure_ascii=False)


def _class_key(item: Mapping[str, Any]) -> str:
    return json.dumps(
        [
            item.get("class_uri"), item.get("class_label"),
            sorted(Counter(_row_key(row, QUALITY_FIELDS) for row in item["qualities"]).items()),
            sorted(Counter(_row_key(row, ACTIVITY_FIELDS) for row in item["activities"]).items()),
        ],
        ensure_ascii=False,
    )


def _ordered_class_key(item: Mapping[str, Any]) -> str:
    return json.dumps(
        [
            item.get("class_uri"), item.get("class_label"),
            [_row_key(row, QUALITY_FIELDS) for row in item["qualities"]],
            [_row_key(row, ACTIVITY_FIELDS) for row in item["activities"]],
        ],
        ensure_ascii=False,
    )


def compare_views(expected: Mapping[str, Any], recovered: Mapping[str, Any]) -> dict[str, Any]:
    """Compare two views as a multiset of rows, and report whether order survived.

    Equality is decided on the multiset because row order is recovered from
    ``(create_dt, primary key)`` and ties on the clock are broken by a random
    identifier. Whether the order was also preserved is reported beside it, so a
    reordering is visible without being counted as a loss of content.
    """
    expected_classes = expected["classes"]
    recovered_classes = recovered["classes"]
    equal = (
        Counter(_class_key(item) for item in expected_classes)
        == Counter(_class_key(item) for item in recovered_classes)
    )
    order_preserved = [_ordered_class_key(item) for item in expected_classes] == [
        _ordered_class_key(item) for item in recovered_classes
    ]
    agreement: dict[str, list[int]] = {}
    by_uri = {item["class_uri"]: item for item in recovered_classes}
    for item in expected_classes:
        match = by_uri.get(item["class_uri"])
        for kind, fields in (("quality", QUALITY_FIELDS), ("activity", ACTIVITY_FIELDS)):
            plural = "qualities" if kind == "quality" else "activities"
            wanted = sorted(item[plural], key=lambda row: json.dumps(row, sort_keys=True))
            found = sorted(
                match[plural] if match else [], key=lambda row: json.dumps(row, sort_keys=True)
            )
            for name in fields:
                slot = agreement.setdefault(f"{kind}.{name}", [0, 0])
                for index, row in enumerate(wanted):
                    slot[1] += 1
                    if index < len(found) and found[index].get(name) == row.get(name):
                        slot[0] += 1
    return {
        "equal": equal,
        "order_preserved": order_preserved,
        "field_agreement": agreement,
        "expected_classes": len(expected_classes),
        "recovered_classes": len(recovered_classes),
    }


def ontology_row_counts(view: Mapping[str, Any]) -> dict[str, int]:
    return {
        "ontology": len(view["classes"]),
        "quality": sum(len(item["qualities"]) for item in view["classes"]),
        "potential": sum(len(item["activities"]) for item in view["classes"]),
    }


# --------------------------------------------------------------------------
# Model state
# --------------------------------------------------------------------------

@dataclass
class ModelVersion:
    number: int
    kind: str
    expected_status: str
    view: dict[str, Any]
    history_id: str | None = None

    def as_record(self) -> dict[str, Any]:
        counts = ontology_row_counts(self.view)
        return {
            "number": self.number, "kind": self.kind, "status": self.expected_status,
            "ontology_rows": counts["ontology"], "quality_rows": counts["quality"],
            "potential_rows": counts["potential"], "history_id": self.history_id,
        }


@dataclass
class ModelDocument:
    document_id: str
    name: str
    owner_company: str
    active: bool = True
    versions: list[ModelVersion] = field(default_factory=list)
    audit: Counter = field(default_factory=Counter)

    def next_number(self) -> int:
        return (self.versions[-1].number + 1) if self.versions else 1


@dataclass
class ModelState:
    """Per-company documents, version chains and expected audit counts.

    Maintained by the evaluation from what it sent and what the registered
    decision table says should follow, never read back from the application. A
    refused or failed save leaves the version chain unchanged, which is the model
    effect of the 422, 503, 400 and 500 outcomes.
    """

    owner_company: str = "Company A"
    documents: dict[str, ModelDocument] = field(default_factory=dict)

    def create_document(self, document_id: str, name: str) -> ModelDocument:
        document = ModelDocument(document_id, name, self.owner_company)
        document.versions.append(ModelVersion(1, "initial", "not_validated", {"classes": []}))
        document.audit[AUDIT_CREATE] += 1
        self.documents[document_id] = document
        return document

    def commit(
        self, document_id: str, kind: str, status: str, content: Mapping[str, Any],
        history_id: str | None = None,
    ) -> ModelVersion:
        document = self.documents[document_id]
        version = ModelVersion(document.next_number(), kind, status, stored_view(content), history_id)
        document.versions.append(version)
        document.audit[AUDIT_SUCCESS] += 1
        return version

    def reject(self, document_id: str) -> None:
        self.documents[document_id].audit[AUDIT_REJECTED] += 1

    def fail(self, document_id: str) -> None:
        self.documents[document_id].audit[AUDIT_ERROR] += 1

    def archive(self, document_id: str) -> None:
        document = self.documents[document_id]
        document.active = False
        document.audit[AUDIT_DELETE] += 1

    def active_ids(self) -> list[str]:
        return [key for key, document in self.documents.items() if document.active]

    def expected_record(self, document_id: str) -> dict[str, Any]:
        document = self.documents[document_id]
        return {
            "document_id": document.document_id,
            "owner_company": document.owner_company,
            "active": document.active,
            "versions": [version.as_record() for version in document.versions],
            "audit": dict(document.audit),
        }


# --------------------------------------------------------------------------
# Operations
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Operation:
    """One generated step, replayable from its name and two picks.

    The picks are resolved against the model at execution time (``doc_pick`` over
    the active documents, ``payload_pick`` over a payload pool), so a candidate
    sequence made by deleting steps is still a well-defined sequence.
    """

    name: str
    doc_pick: int = 0
    payload_pick: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "doc_pick": self.doc_pick, "payload_pick": self.payload_pick}


def operation_available(name: str, active_documents: int, flags: Mapping[str, bool], cap: int) -> bool:
    """The precondition of an operation, given how many documents are active."""
    if name == "create_document":
        return active_documents < cap
    if name in NEEDS_DOCUMENT and active_documents < 1:
        return False
    if name == "concurrent_pair" and not flags.get("multi_worker"):
        return False
    if name == "attempt_unavailable" and not flags.get("graphdb_control"):
        return False
    return True


def generate_operation(
    rng: random.Random, active_documents: int, weights: Mapping[str, float],
    flags: Mapping[str, bool], cap: int,
) -> Operation:
    """Draw one operation among those whose precondition holds, by registered weight.

    Valid sequences are built by construction. Filtering generated sequences until
    one qualifies would skew the surviving population toward trivial cases, which
    is the false sense of security a property-based suite has to avoid.
    """
    names = [
        name for name, weight in weights.items()
        if weight > 0 and operation_available(name, active_documents, flags, cap)
    ]
    if not names:
        raise ValueError("no registered operation is available")
    chosen = rng.choices(names, weights=[weights[name] for name in names], k=1)[0]
    return Operation(chosen, rng.randrange(1_000_000), rng.randrange(1_000_000))


def sequence_is_valid(ops: Sequence[Operation], flags: Mapping[str, bool], cap: int) -> bool:
    """The validity predicate used while reducing a failing sequence."""
    active = 0
    for op in ops:
        if not operation_available(op.name, active, flags, cap):
            return False
        if op.name == "create_document":
            active += 1
        elif op.name == "archive":
            active -= 1
    return True


def shrink_sequence(
    ops: Sequence[Operation],
    still_fails: Callable[[Sequence[Operation]], bool],
    is_valid: Callable[[Sequence[Operation]], bool],
    *,
    budget: int = 60,
) -> tuple[list[Operation], dict[str, Any]]:
    """Reduce a failing sequence by deleting chunks while the failure survives.

    A candidate is kept only if it is still a valid sequence and still fails;
    otherwise it is backed out. The result is reduced, not proven minimal, and the
    budget bounds the number of re-executions because each one runs against the
    deployed application.
    """
    current = list(ops)
    evaluations = accepted = 0
    exhausted = False
    chunk = max(1, len(current) // 2)
    while chunk >= 1 and not exhausted:
        index = 0
        progressed = False
        while index < len(current) and not exhausted:
            candidate = current[:index] + current[index + chunk:]
            if candidate and is_valid(candidate):
                if evaluations >= budget:
                    exhausted = True
                    break
                evaluations += 1
                if still_fails(candidate):
                    current = candidate
                    accepted += 1
                    progressed = True
                    continue
            index += chunk
        if not progressed:
            chunk //= 2
    return current, {
        "evaluations": evaluations, "accepted": accepted,
        "reduced_from": len(ops), "reduced_to": len(current), "fixpoint": not exhausted,
    }


# --------------------------------------------------------------------------
# Snapshot arithmetic and chain checks
# --------------------------------------------------------------------------

def version_major(text: Any) -> int | None:
    try:
        return int(str(text).split(".")[0])
    except (TypeError, ValueError):
        return None


def snapshot_totals(snapshot: Mapping[str, Any]) -> dict[str, int]:
    history = snapshot.get("history") or []
    return {
        "history": len(history),
        "ontology": sum(int(row.get("ontology_rows", 0)) for row in history),
        "quality": sum(int(row.get("quality_rows", 0)) for row in history),
        "potential": sum(int(row.get("potential_rows", 0)) for row in history),
        "mapping": sum(int(row.get("mapping_rows", 0)) for row in history),
    }


def check_chain(history: Iterable[Mapping[str, Any]]) -> list[str]:
    """Return the chain defects of one document's history rows, in commit order."""
    rows = list(history)
    problems: list[str] = []
    numbers = [version_major(row.get("version")) for row in rows]
    if any(number is None for number in numbers):
        problems.append("unreadable_version_number")
        return problems
    if len(set(numbers)) != len(numbers):
        problems.append("duplicate_version_number")
    if any(later <= earlier for earlier, later in zip(numbers, numbers[1:])):
        problems.append("not_strictly_increasing")
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        problems.append("gap_in_version_numbers")
    ids = [row.get("id") for row in rows]
    if len(set(ids)) != len(ids):
        problems.append("duplicate_history_id")
    if rows and rows[0].get("previous") is not None:
        problems.append("first_version_has_predecessor")
    for earlier, later in zip(rows, rows[1:]):
        if later.get("previous") != earlier.get("id"):
            problems.append("predecessor_mismatch")
            break
    previous_of = {row.get("id"): row.get("previous") for row in rows}
    for row in rows:
        seen: set[Any] = set()
        cursor = row.get("id")
        while cursor is not None and cursor in previous_of:
            if cursor in seen:
                problems.append("cycle")
                break
            seen.add(cursor)
            cursor = previous_of[cursor]
    return sorted(set(problems))


def _summary_status(summary: Any) -> str | None:
    if not summary:
        return None
    try:
        return json.loads(summary).get("overall_status") if isinstance(summary, str) else summary.get("overall_status")
    except (ValueError, AttributeError):
        return None


# --------------------------------------------------------------------------
# Invariants
# --------------------------------------------------------------------------

def _result(invariant: str, checked: bool, violated: bool, count: int = 0, detail: str = "") -> dict[str, Any]:
    return {"id": invariant, "checked": bool(checked), "violated": bool(violated), "count": int(count), "detail": detail}


def evaluate_invariants(
    expected: Mapping[str, Any], snapshot: Mapping[str, Any], context: Mapping[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Evaluate all fourteen invariants for one document after one operation.

    ``expected`` is the model's record, ``snapshot`` what the direct database
    reader saw, and ``context`` what this step did (its refusal, its archive, its
    recovery comparison, its tenant probes). An invariant with nothing to examine
    reports ``checked`` false, so a checker that silently skips is visible rather
    than counted as a pass.
    """
    context = context or {}
    history = list(snapshot.get("history") or [])
    document = snapshot.get("document") or {}
    audit = snapshot.get("audit") or {}
    results: dict[str, dict[str, Any]] = {}

    # I01 -- unique, strictly increasing version numbers.
    numbers = [version_major(row.get("version")) for row in history]
    increasing = all(n is not None for n in numbers) and all(b > a for a, b in zip(numbers, numbers[1:]))
    results["I01"] = _result("I01", bool(history), bool(history) and not increasing,
                             0 if increasing or not history else 1,
                             "" if increasing else f"versions in commit order: {numbers}")

    # I02 -- semantic recovery of the submitted content over the registered field set.
    recovery = context.get("recovery")
    results["I02"] = _result(
        "I02", recovery is not None, bool(recovery) and not recovery.get("equal", False),
        0 if not recovery or recovery.get("equal") else 1,
        "" if not recovery or recovery.get("equal") else json.dumps(recovery.get("field_agreement", {}), sort_keys=True)[:400],
    )

    # I03 -- a complete, linear predecessor chain with no break and no cycle.
    chain = check_chain(history)
    results["I03"] = _result("I03", bool(history), bool(chain), len(chain), ",".join(chain))

    # I04 / I12 -- one success audit row per committed version.
    success = int(audit.get(AUDIT_SUCCESS, 0))
    committed = max(0, len(history) - 1)
    shortfall = max(0, committed - success)
    results["I04"] = _result(
        "I04", bool(history), bool(history) and success != committed,
        abs(success - committed), f"audit rows {success}, committed versions {committed}",
    )
    results["I12"] = _result("I12", bool(history), False, shortfall, "versions with no success audit row")

    # I05 -- a refused or failed save leaves no version-scoped row.
    before, after = context.get("before_totals"), context.get("after_totals")
    refusal = bool(context.get("refusal")) and before is not None and after is not None
    delta = 0 if not refusal else sum(abs(int(after.get(k, 0)) - int(before.get(k, 0))) for k in set(before) | set(after))
    results["I05"] = _result("I05", refusal, refusal and delta != 0, delta, f"before {before}, after {after}" if refusal and delta else "")

    # I06 -- an archived document retains its rows.
    archived_now = bool(context.get("archived_now"))
    retained = before is not None and after is not None and before == after
    archive_flag = document.get("status") == "archived"
    results["I06"] = _result(
        "I06", archived_now, archived_now and not (retained and archive_flag),
        0 if not archived_now or (retained and archive_flag) else 1,
        "" if not archived_now or (retained and archive_flag) else f"retained={retained}, flagged={archive_flag}",
    )

    # I07 -- tenant isolation: every probe refused, every row owned by the owner.
    # The audit list is the one endpoint that answers 200 to the other tenant, so
    # its isolation is an empty listing, not a refusal: whatever rows of this
    # document the other tenant's user can list are a leak.
    probes = context.get("tenant_probe")
    audit_probe = context.get("audit_probe")
    leaked = [status for status in (probes or []) if status not in (403, 404)]
    audit_leak = int((audit_probe or {}).get("other_visible", 0))
    foreign = [row for row in history if row.get("company_id") not in (None, snapshot.get("owner_company_id"))] \
        if snapshot.get("owner_company_id") else []
    results["I07"] = _result(
        "I07", probes is not None or audit_probe is not None or bool(history),
        bool(leaked) or bool(foreign) or audit_leak > 0, len(leaked) + len(foreign) + audit_leak,
        f"probe statuses {leaked}, rows owned elsewhere {len(foreign)}, audit rows listed to the other tenant {audit_leak}"
        if leaked or foreign or audit_leak else "",
    )

    # I08 -- no error or incomplete content is committed.
    committed_bad = [row for row in history if row.get("status") in {"error", "incomplete"}]
    results["I08"] = _result("I08", bool(history), bool(committed_bad), len(committed_bad), "")

    # I09 -- a pass or warning outcome is preserved on the stored version.
    wanted = [v for v in expected.get("versions", []) if v.get("status") in GATE_ACCEPTED]
    mismatches = 0
    if len(history) == len(expected.get("versions", [])):
        for model_version, row in zip(expected.get("versions", []), history):
            if model_version.get("status") in GATE_ACCEPTED:
                if row.get("status") != model_version["status"] or _summary_status(row.get("summary")) != model_version["status"]:
                    mismatches += 1
    else:
        mismatches = abs(len(history) - len(expected.get("versions", []))) or 1
    results["I09"] = _result("I09", bool(wanted), bool(wanted) and mismatches > 0, mismatches, "")

    # I10 -- the denormalised latest version equals the newest history version.
    latest = document.get("version_latest")
    newest = numbers[-1] if numbers and numbers[-1] is not None else None
    diverged = latest is not None and newest is not None and version_major(latest) != newest
    results["I10"] = _result("I10", latest is not None and bool(history), False, 1 if diverged else 0,
                             f"column {latest}, newest history row {newest}" if diverged else "")

    # I11 -- every committed version carries a status and a summary.
    bad_status = 0
    for row in history:
        status = row.get("status")
        major = version_major(row.get("version"))
        if not status or (status == "not_validated" and major != 1):
            bad_status += 1
        elif major != 1 and not row.get("summary"):
            bad_status += 1
    results["I11"] = _result("I11", bool(history), bad_status > 0, bad_status, "")

    # I13 -- a forced constraint failure leaves an error audit row with no version.
    error_rows = int(audit.get(AUDIT_ERROR, 0))
    expected_errors = int((expected.get("audit") or {}).get(AUDIT_ERROR, 0))
    results["I13"] = _result("I13", bool(history), error_rows != expected_errors, error_rows,
                             f"observed {error_rows}, model {expected_errors}" if error_rows != expected_errors else "")

    # I14 -- a legacy-shaped or empty payload commits a version with zero ontology rows.
    legacy_versions = [
        (version, row) for version, row in zip(expected.get("versions", []), history)
        if version.get("kind") in {"legacy", "empty"}
    ]
    zero_rows = sum(1 for _, row in legacy_versions if int(row.get("ontology_rows", 0)) == 0)
    results["I14"] = _result("I14", bool(legacy_versions), False, zero_rows, "")
    return results


def _listed_total(observed: Mapping[str, Any]) -> int | None:
    """Rows an audit listing reported, 0 for a refusal, None when it did not answer."""
    status = observed.get("status_code")
    body = observed.get("body")
    if status == 200 and isinstance(body, Mapping):
        return int(body.get("total", len(body.get("logs") or [])))
    if status in (401, 403, 404):
        return 0
    return None


def audit_probe_result(
    database_rows: Sequence[Mapping[str, Any]], admin: Mapping[str, Any], owner: Mapping[str, Any],
    other: Mapping[str, Any],
) -> dict[str, Any]:
    """What the audit list endpoint showed three callers, against what the table holds.

    The endpoint scopes a non-administrator by an inner join through the actor's
    company, so a row with a NULL ``user_id`` matches no company and is invisible
    to every standard user (fact 13). The administrator is not joined and sees
    every row. The owner should therefore see the database count minus the NULL
    rows, and the other tenant should see none.
    """
    held = len(database_rows)
    null_user = sum(1 for row in database_rows if row.get("user_id") is None)
    admin_seen, owner_seen, other_seen = _listed_total(admin), _listed_total(owner), _listed_total(other)
    unreadable = [
        name for name, seen in (("admin", admin_seen), ("owner", owner_seen), ("other", other_seen)) if seen is None
    ]
    owner_hidden = max(0, held - (owner_seen or 0)) if owner_seen is not None else None
    return {
        "database_rows": held,
        "null_user_id_rows": null_user,
        "admin_visible": admin_seen,
        "owner_visible": owner_seen,
        "other_visible": other_seen or 0,
        "owner_hidden": owner_hidden,
        "owner_hidden_beyond_null_user": (
            max(0, owner_hidden - null_user) if owner_hidden is not None else None
        ),
        "admin_missing": max(0, held - admin_seen) if admin_seen is not None else None,
        "unreadable": unreadable,
        "statuses": {
            "admin": admin.get("status_code"), "owner": owner.get("status_code"), "other": other.get("status_code"),
        },
    }


# Invariants whose ``count`` is a *state* of one document at one step: how many
# error audit rows it holds, how many zero-row legacy versions it holds. Summed
# over steps, a document that holds three of them is counted three more times at
# every later step. Their registered measure is the number of new events, which
# is the increase of the state between two snapshots of the same document.
STATE_COUNTED = frozenset({"I10", "I12", "I13", "I14"})


class EventCounter:
    """Turn the per-step state of an invariant into a count of new events.

    One instance follows one run. For each ``(document, invariant)`` it remembers
    the state last seen and reports only the increase, so a forced failure counts
    once when it happens and not again at every later step of that document. A
    decrease (which no registered operation causes) counts as nothing.
    """

    def __init__(self) -> None:
        self._last: dict[tuple[str, str], int] = {}

    def observe(self, document_id: str, invariant: str, count: int) -> int:
        if invariant not in STATE_COUNTED:
            return int(count)
        key = (document_id, invariant)
        previous = self._last.get(key, 0)
        self._last[key] = int(count)
        return max(0, int(count) - previous)


def generator_weights(operations: Iterable[Mapping[str, Any]]) -> dict[str, float]:
    return {str(item["name"]): float(item["weight"]) for item in operations}


def expected_gate_http(status: str) -> int:
    return {"pass": 200, "warning": 200, "error": 422, "incomplete": 503}.get(status, 503)
