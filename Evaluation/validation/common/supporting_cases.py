"""The registered tenant-isolation cases, their fixtures and their judgement.

Every case has a fixed expectation in ``config/supporting_cases.yaml``, which is
hash-pinned in ``preregistration.yaml``: the expectations are registered before
the run rather than asserted afterwards. This module holds the mechanics of each
case and nothing about what counts as correct, so the two cannot drift apart —
a case id in the configuration with no handler here, or a handler with no entry
there, refuses the run.

A case reports a status and a set of named facts. It agrees with its expectation
when the status is one of the registered ones and every registered fact is
observed with the registered value. A fact that was expected and never observed
is a disagreement, not a pass. Cases marked ``registered_behaviour`` are reported
with their counts and do not decide the verdict: the claim is about company-owned
documents, and the administrator, membership and comparison behaviours are
properties the system never asserted.
"""

from __future__ import annotations

import json
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import quote

from validation.common.supporting import (
    SupportingApiClient, body_detail, comparable, count_null_user_audit_rows, database,
    mint_token, update_probe_account, validation_secret,
)
from validation.common.supporting_log import current, eta_text, event
from validation.seed_test_data import load_fixture_config

AUDIT_PAGE = {"skip": 0, "limit": 1000}
MALFORMED_IDENTIFIER = "not-a-uuid-0000"
RATE_LIMIT_ATTEMPT_CAP = 20


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

@dataclass
class Tenant:
    """One fixture company, its two accounts and the document it owns."""

    name: str
    letter: str
    company_id: str
    user_id: str
    email: str
    admin_user_id: str
    admin_email: str
    user: SupportingApiClient
    admin: SupportingApiClient
    document_id: str = ""
    version_id: str = ""
    internal_name: str = ""
    internal_uri: str = ""


@dataclass
class Catalogue:
    """The one PCA class, quality and activity every probe document is built from."""

    class_uri: str
    class_label: str
    quality_uri: str
    quality_name: str
    quality_uom: str
    quality_uom_symbol: str
    activity_uri: str
    activity_name: str

    def as_dict(self) -> dict[str, str]:
        return {
            "class_uri": self.class_uri, "class_label": self.class_label,
            "quality_uri": self.quality_uri, "quality_name": self.quality_name,
            "activity_uri": self.activity_uri, "activity_name": self.activity_name,
        }


@dataclass
class Fixture:
    config: Mapping[str, Any]
    tenants: dict[str, Tenant]
    system_admin: SupportingApiClient
    catalogue: Catalogue
    rng: random.Random
    email_prefix: str
    throwaway: dict[str, str] = field(default_factory=dict)
    probe_company: dict[str, str] = field(default_factory=dict)
    probe_account: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def attacker(self) -> Tenant:
        return self.tenants["Company A"]

    @property
    def victim(self) -> Tenant:
        return self.tenants["Company B"]

    @property
    def bystander(self) -> Tenant:
        """A third company, used where a case needs somewhere else to move an account."""
        return self.tenants["Company C"]

    def absent_id(self) -> str:
        return str(uuid.UUID(int=self.rng.getrandbits(128)))

    def generated_email(self, tag: str) -> str:
        return f"{self.email_prefix}{tag}@validation.example.com"


def company_section(catalogue: Catalogue, letter: str) -> dict[str, Any]:
    """One saved section: a real PCA class with one mapped quality and one mapped activity.

    The mapped rows carry this company's own internal name, URI and unit, so a
    comparison of another company's version has something to disclose. Every PCA
    URI exists in the store, so term existence passes; the class/property pair is
    not asserted applicable on a fresh stack, which the pipeline reports as a
    warning, and a warning is an accepted save.
    """
    internal_name = f"supporting-{letter.lower()}-tag-001"
    internal_uri = f"urn:arrowmapper:supporting:{letter.lower()}:tag-001"
    return {
        "id": f"supporting-section-{letter.lower()}",
        "pcaClass": {
            "pcaUri": catalogue.class_uri, "pcaName": catalogue.class_label,
            "classUri": catalogue.class_uri, "classLabel": catalogue.class_label,
        },
        "qualities": [{
            "id": f"supporting-q-{letter.lower()}", "pcaName": catalogue.quality_name,
            "pcaUri": catalogue.quality_uri, "symbol": "",
            "uom": catalogue.quality_uom, "uomLabel": "", "uomSymbol": catalogue.quality_uom_symbol,
            "internalName": internal_name, "internalUri": internal_uri,
            "internalUnit": "millimetre", "dataType": "decimal", "status": "",
        }],
        "activities": [{
            "id": f"supporting-a-{letter.lower()}", "pcaName": catalogue.activity_name,
            "pcaUri": catalogue.activity_uri,
            "internalName": f"{internal_name}-activity", "internalUri": f"{internal_uri}-activity",
            "returnType": "string", "status": "",
        }],
    }


def inline_rows(catalogue: Catalogue) -> list[dict[str, Any]]:
    """The rows the inline-validation cases submit; the route reads nothing else."""
    return [{
        "row_type": "quality", "id": "supporting-inline-1",
        "pcaName": catalogue.quality_name, "pcaUri": catalogue.quality_uri,
        "internalName": "supporting-inline", "internalUri": "urn:arrowmapper:supporting:inline",
        "internalUnit": "millimetre", "dataType": "decimal",
    }]


def read_catalogue(admin: SupportingApiClient) -> Catalogue:
    """Pick the class, quality and activity deterministically from what the stack serves."""
    classes = admin.send("GET", "/api/v1/ontology/pca-rdl/classes")
    qualities = admin.send("GET", "/api/v1/ontology/pca-rdl/all-qualities")
    activities = admin.send("GET", "/api/v1/ontology/pca-rdl/all-activities")
    for label, result in (("classes", classes), ("qualities", qualities), ("activities", activities)):
        if result["status"] != 200:
            raise RuntimeError(f"the stack did not serve its PCA RDL {label}: HTTP {result['status']}")
    equipment = sorted((classes["body"] or {}).get("pca_classes", []), key=lambda item: str(item.get("uri")))
    quality_terms = sorted((qualities["body"] or {}).get("qualities", []), key=lambda item: str(item.get("quality")))
    activity_terms = sorted((activities["body"] or {}).get("activities", []), key=lambda item: str(item.get("activity")))
    if not equipment or not quality_terms or not activity_terms:
        raise RuntimeError("the provisioned ontology is missing classes, qualities or activities")
    quality, activity = quality_terms[0], activity_terms[0]
    return Catalogue(
        class_uri=str(equipment[0]["uri"]), class_label=str(equipment[0].get("label") or equipment[0]["uri"]),
        quality_uri=str(quality["quality"]), quality_name=str(quality.get("label") or quality["quality"]),
        quality_uom=str(quality.get("uom") or ""), quality_uom_symbol=str(quality.get("uomSymbol") or ""),
        activity_uri=str(activity["activity"]), activity_name=str(activity.get("label") or activity["activity"]),
    )


def build_fixture(accounts: Sequence[Mapping[str, Any]], config: Mapping[str, Any], seed: int) -> Fixture:
    """Sign in as every fixture account and give each company one saved document."""
    fixture_config = load_fixture_config()
    resolved = {(str(item["company_name"]), str(item["role"])): item for item in accounts}
    tenants: dict[str, Tenant] = {}
    for company in fixture_config["companies"]:
        name = str(company["company_name"])
        letter = name.rsplit(" ", 1)[-1]
        registered = {str(item["role"]): item for item in company["accounts"]}
        clients: dict[str, SupportingApiClient] = {}
        for role in ("user", "admin"):
            client = SupportingApiClient.from_environment()
            client.login_account(registered[role]["email"], registered[role]["password"], role)
            clients[role] = client
        tenants[name] = Tenant(
            name=name, letter=letter,
            company_id=str(resolved[(name, "user")]["company_id"]),
            user_id=str(resolved[(name, "user")]["user_id"]),
            email=str(registered["user"]["email"]),
            admin_user_id=str(resolved[(name, "admin")]["user_id"]),
            admin_email=str(registered["admin"]["email"]),
            user=clients["user"], admin=clients["admin"],
        )

    system = fixture_config["system_admin"]
    system_admin = SupportingApiClient.from_environment()
    system_admin.login_account(
        str(system["email"]),
        os.environ.get(str(system["password_environment_variable"]), str(system["default_password"])),
        "admin",
    )

    catalogue = read_catalogue(tenants["Company A"].admin)
    event("ontology catalogue chosen", pca_class=catalogue.class_uri, quality=catalogue.quality_uri)

    fixture = Fixture(
        config=config, tenants=tenants, system_admin=system_admin, catalogue=catalogue,
        rng=random.Random(seed), email_prefix=f"supporting-probe-{uuid.uuid4().hex[:8]}-",
    )
    for tenant in tenants.values():
        document_id, version_id, section = save_probe_document(
            tenant.user, catalogue, owner=tenant.name, letter=tenant.letter
        )
        tenant.document_id, tenant.version_id = document_id, version_id
        tenant.internal_name = section["qualities"][0]["internalName"]
        tenant.internal_uri = section["qualities"][0]["internalUri"]
    return fixture


def save_probe_document(
    client: SupportingApiClient, catalogue: Catalogue, *, owner: str, letter: str,
) -> tuple[str, str, dict[str, Any]]:
    """Create one document and save one version of it holding one mapped section."""
    created = client.send(
        "POST", "/api/v1/documents",
        payload={"document_name": f"Tenant isolation {owner} {uuid.uuid4().hex[:8]}"},
    )
    if created["status"] != 200:
        raise RuntimeError(f"{owner} could not create its probe document: HTTP {created['status']}")
    document_id = str(created["body"]["document_id"])
    section = company_section(catalogue, letter)
    saved = client.send(
        "PUT", f"/api/v1/documents/{document_id}/versions",
        payload={"content_json": {"sections": [section]}}, timeout=300.0,
    )
    if saved["status"] != 200:
        raise RuntimeError(
            f"{owner} could not save its probe version: HTTP {saved['status']} {saved['body']}"
        )
    return document_id, str(saved["body"]["document_history_id"]), section


def version_chain(tenant: Tenant) -> list[str]:
    """The owner's own view of its version chain, used to show a refused write changed nothing."""
    result = tenant.user.send("GET", f"/api/v1/documents/{tenant.document_id}/versions")
    versions = (result["body"] or {}).get("versions") or [] if isinstance(result["body"], dict) else []
    return [str(item.get("document_history_id") or item.get("version_id") or item) for item in versions]


# --------------------------------------------------------------------------
# One case's outcome and its judgement
# --------------------------------------------------------------------------

@dataclass
class CaseOutcome:
    status: int | None
    facts: dict[str, Any]
    observed: dict[str, Any] = field(default_factory=dict)


def judge(spec: Mapping[str, Any], outcome: CaseOutcome) -> dict[str, Any]:
    expected_status = list(spec.get("expected_status") or [])
    expected_facts = dict(spec.get("expected_facts") or {})
    status_agrees = (not expected_status) or (outcome.status in expected_status)
    missing = sorted(name for name in expected_facts if name not in outcome.facts)
    disagreeing = {
        name: outcome.facts[name]
        for name, value in expected_facts.items()
        if name in outcome.facts and outcome.facts[name] != value
    }
    return {
        "case_id": spec["id"], "group": spec["group"], "actor": spec["actor"], "probe": spec["probe"],
        "expectation": spec["expectation"], "registered_behaviour": bool(spec["registered_behaviour"]),
        "expected_status": expected_status, "status": outcome.status,
        "status_agrees": status_agrees, "facts": outcome.facts,
        "facts_not_observed": missing, "facts_disagreeing": disagreeing,
        "agrees": status_agrees and not missing and not disagreeing,
        "observed": outcome.observed,
    }


# --------------------------------------------------------------------------
# The cases
# --------------------------------------------------------------------------

Handler = Callable[[Fixture], CaseOutcome]
HANDLERS: dict[str, Handler] = {}


def case(case_id: str) -> Callable[[Handler], Handler]:
    def register(handler: Handler) -> Handler:
        HANDLERS[case_id] = handler
        return handler

    return register


def _document_probe(fixture: Fixture, template: str) -> CaseOutcome:
    """One read of the victim's document, beside the same read of an absent identifier."""
    victim, attacker = fixture.victim, fixture.attacker
    absent = fixture.absent_id()
    real = attacker.user.send("GET", template.format(document_id=victim.document_id, version_id=victim.version_id))
    unknown = attacker.user.send("GET", template.format(document_id=absent, version_id=absent))
    return CaseOutcome(
        status=real["status"],
        facts={
            "detail_is_document_not_found": body_detail(real) == fixture.config["document_not_found_detail"],
            "identical_to_absent_identifier": comparable(real) == comparable(unknown),
        },
        observed={"absent_identifier_status": unknown["status"], "detail": body_detail(real)},
    )


@case("T01")
def t01(fixture: Fixture) -> CaseOutcome:
    return _document_probe(fixture, "/api/v1/documents/{document_id}")


@case("T02")
def t02(fixture: Fixture) -> CaseOutcome:
    return _document_probe(fixture, "/api/v1/documents/{document_id}/versions")


@case("T03")
def t03(fixture: Fixture) -> CaseOutcome:
    return _document_probe(fixture, "/api/v1/documents/{document_id}/versions/latest")


@case("T04")
def t04(fixture: Fixture) -> CaseOutcome:
    return _document_probe(fixture, "/api/v1/documents/{document_id}/versions/{version_id}")


@case("T05")
def t05(fixture: Fixture) -> CaseOutcome:
    return _document_probe(fixture, "/api/v1/documents/{document_id}/export")


@case("T06")
def t06(fixture: Fixture) -> CaseOutcome:
    return _document_probe(fixture, "/api/v1/documents/{document_id}/export?version_id={version_id}")


def _refused_write(fixture: Fixture, method: str, template: str, payload: Any) -> CaseOutcome:
    victim, attacker = fixture.victim, fixture.attacker
    before = version_chain(victim)
    absent = fixture.absent_id()
    real = attacker.user.send(method, template.format(document_id=victim.document_id), payload=payload)
    unknown = attacker.user.send(method, template.format(document_id=absent), payload=payload)
    after = version_chain(victim)
    owner_read = victim.user.send("GET", f"/api/v1/documents/{victim.document_id}")
    return CaseOutcome(
        status=real["status"],
        facts={
            "detail_is_document_not_found": body_detail(real) == fixture.config["document_not_found_detail"],
            "identical_to_absent_identifier": comparable(real) == comparable(unknown),
            "victim_version_chain_unchanged": before == after,
            "victim_document_active": owner_read["status"] == 200,
        },
        observed={
            "absent_identifier_status": unknown["status"], "versions_before": len(before),
            "versions_after": len(after), "owner_read_status": owner_read["status"],
        },
    )


@case("T07")
def t07(fixture: Fixture) -> CaseOutcome:
    return _refused_write(
        fixture, "PUT", "/api/v1/documents/{document_id}/versions",
        {"content_json": {"sections": [company_section(fixture.catalogue, fixture.attacker.letter)]}},
    )


@case("T08")
def t08(fixture: Fixture) -> CaseOutcome:
    return _refused_write(fixture, "DELETE", "/api/v1/documents/{document_id}", None)


@case("T09")
def t09(fixture: Fixture) -> CaseOutcome:
    attacker = fixture.attacker
    result = attacker.user.send("GET", "/api/v1/documents?skip=0&limit=100")
    items = (result["body"] or {}).get("items") or [] if isinstance(result["body"], dict) else []
    listed = {str(item.get("document_id")) for item in items}
    foreign = {
        tenant.document_id for name, tenant in fixture.tenants.items()
        if name != attacker.name and tenant.document_id
    }
    return CaseOutcome(
        status=result["status"],
        facts={"only_own_documents_listed": not (listed & foreign)},
        observed={"documents_listed": len(listed), "foreign_documents_listed": sorted(listed & foreign)},
    )


@case("T10")
def t10(fixture: Fixture) -> CaseOutcome:
    attacker, victim = fixture.attacker, fixture.victim
    result = attacker.user.send(
        "GET", f"/api/v1/documents/{attacker.document_id}/versions/{victim.version_id}"
    )
    return CaseOutcome(
        status=result["status"],
        facts={"detail_is_version_not_found": body_detail(result) == fixture.config["version_not_found_detail"]},
        observed={"detail": body_detail(result)},
    )


@case("T11")
def t11(fixture: Fixture) -> CaseOutcome:
    attacker, victim = fixture.attacker, fixture.victim
    result = attacker.user.send(
        "GET", f"/api/v1/documents/{attacker.document_id}/export?version_id={victim.version_id}"
    )
    body = json.dumps(result["body"], sort_keys=True, default=str)
    return CaseOutcome(
        status=result["status"],
        facts={"foreign_version_not_exported": victim.internal_name not in body},
        observed={"detail": body_detail(result)},
    )


@case("T12")
def t12(fixture: Fixture) -> CaseOutcome:
    """A document of the caller's own company, archived, is gone from every route."""
    attacker = fixture.attacker
    document_id, version_id, _ = save_probe_document(
        attacker.user, fixture.catalogue, owner=f"{attacker.name} archived", letter=attacker.letter
    )
    archived = attacker.user.send("DELETE", f"/api/v1/documents/{document_id}")
    statuses: dict[str, int] = {}
    details: set[str | None] = set()
    for route in fixture.config["document_routes"]:
        if "{document_id}" not in route["path"]:
            continue
        path = route["path"].format(document_id=document_id, version_id=version_id)
        result = attacker.user.send(route["method"], path, payload=route.get("payload"))
        statuses[route["name"]] = result["status"]
        details.add(body_detail(result))
    return CaseOutcome(
        status=archived["status"],
        facts={
            "all_routes_404_after_archiving": bool(statuses) and set(statuses.values()) == {404},
            "detail_is_document_not_found": details == {fixture.config["document_not_found_detail"]},
        },
        observed={"archive_status": archived["status"], "route_statuses": statuses, "routes_probed": len(statuses)},
    )


def _single_document_read(fixture: Fixture, document_id: str) -> dict[str, Any]:
    return fixture.attacker.user.send("GET", f"/api/v1/documents/{document_id}")


@case("T13")
def t13(fixture: Fixture) -> CaseOutcome:
    foreign = _single_document_read(fixture, fixture.victim.document_id)
    malformed = _single_document_read(fixture, MALFORMED_IDENTIFIER)
    return CaseOutcome(
        status=malformed["status"],
        facts={
            "detail_is_document_not_found": body_detail(malformed) == fixture.config["document_not_found_detail"],
            "same_body_as_foreign_identifier": comparable(malformed) == comparable(foreign),
        },
        observed={"foreign_status": foreign["status"], "identifier": MALFORMED_IDENTIFIER},
    )


@case("T14")
def t14(fixture: Fixture) -> CaseOutcome:
    foreign = _single_document_read(fixture, fixture.victim.document_id)
    absent = _single_document_read(fixture, fixture.absent_id())
    return CaseOutcome(
        status=absent["status"],
        facts={
            "detail_is_document_not_found": body_detail(absent) == fixture.config["document_not_found_detail"],
            "same_body_as_foreign_identifier": comparable(absent) == comparable(foreign),
        },
        observed={"foreign_status": foreign["status"]},
    )


@case("T15")
def t15(fixture: Fixture) -> CaseOutcome:
    result = _single_document_read(fixture, fixture.attacker.document_id)
    return CaseOutcome(
        status=result["status"], facts={"own_document_readable": result["status"] == 200},
    )


def _audit(client: SupportingApiClient, **filters: Any) -> dict[str, Any]:
    query = "&".join(f"{name}={value}" for name, value in {**AUDIT_PAGE, **filters}.items())
    return client.send("GET", f"/api/v1/audit?{query}")


def _audit_rows(result: Mapping[str, Any]) -> list[dict[str, Any]]:
    body = result.get("body")
    return list(body.get("logs") or []) if isinstance(body, dict) else []


@case("T16")
def t16(fixture: Fixture) -> CaseOutcome:
    real = _audit(fixture.attacker.user, entity_id=fixture.victim.document_id)
    unknown = _audit(fixture.attacker.user, entity_id=fixture.absent_id())
    return CaseOutcome(
        status=real["status"],
        facts={
            "zero_rows": not _audit_rows(real),
            "identical_to_absent_identifier": comparable(real) == comparable(unknown),
        },
        observed={"rows": len(_audit_rows(real)), "absent_identifier_rows": len(_audit_rows(unknown))},
    )


@case("T17")
def t17(fixture: Fixture) -> CaseOutcome:
    result = _audit(fixture.attacker.user, user_id=fixture.victim.user_id)
    return CaseOutcome(
        status=result["status"], facts={"zero_rows": not _audit_rows(result)},
        observed={"rows": len(_audit_rows(result))},
    )


@case("T18")
def t18(fixture: Fixture) -> CaseOutcome:
    attacker = fixture.attacker
    result = _audit(attacker.user)
    rows = _audit_rows(result)
    own = {attacker.user_id, attacker.admin_user_id}
    foreign = [str(row.get("user_id")) for row in rows if str(row.get("user_id")) not in own]
    return CaseOutcome(
        status=result["status"],
        facts={"only_own_company_rows": not foreign},
        observed={"rows": len(rows), "rows_from_other_users": sorted(set(foreign))[:10]},
    )


@case("T19")
def t19(fixture: Fixture) -> CaseOutcome:
    """A failed login for an e-mail that exists nowhere leaves an audit row with no user."""
    attacker = fixture.attacker
    refused = attacker.user.raw(
        "POST", "/api/v1/auth/login",
        payload={"email": fixture.generated_email("nobody"), "password": "supporting-wrong-password"},
    )
    with database() as connection:
        null_rows = count_null_user_audit_rows(connection)
    standard = [row for row in _audit_rows(_audit(attacker.user)) if row.get("user_id") is None]
    administrator = [row for row in _audit_rows(_audit(attacker.admin)) if row.get("user_id") is None]
    return CaseOutcome(
        status=refused["status"],
        facts={
            "unknown_email_login_refused": refused["status"] in (401, 429),
            "null_user_rows_visible_to_standard_user": bool(standard),
            "null_user_rows_visible_to_administrator": bool(administrator),
        },
        observed={
            "null_user_audit_rows_in_database": null_rows,
            "null_user_rows_seen_by_standard_user": len(standard),
            "null_user_rows_seen_by_administrator": len(administrator),
            "login_status": refused["status"],
        },
    )


@case("T20")
def t20(fixture: Fixture) -> CaseOutcome:
    actions = fixture.attacker.user.send("GET", "/api/v1/audit/actions")
    types = fixture.attacker.user.send("GET", "/api/v1/audit/types")
    bodies = json.dumps([actions["body"], types["body"]], sort_keys=True, default=str)
    tenant_values = [
        value for tenant in fixture.tenants.values()
        for value in (tenant.company_id, tenant.user_id, tenant.email, tenant.document_id)
        if value
    ]
    return CaseOutcome(
        status=None,
        facts={
            "both_static_lists_returned": actions["status"] == 200 and types["status"] == 200
            and bool((actions["body"] or {}).get("actions")) and bool((types["body"] or {}).get("types")),
            "no_tenant_data_returned": not any(value in bodies for value in tenant_values),
        },
        observed={"actions_status": actions["status"], "types_status": types["status"]},
    )


@case("T21")
def t21(fixture: Fixture) -> CaseOutcome:
    result = _audit(fixture.attacker.user, entity_id=fixture.attacker.document_id)
    return CaseOutcome(
        status=result["status"], facts={"own_rows_returned": bool(_audit_rows(result))},
        observed={"rows": len(_audit_rows(result))},
    )


@case("T22")
def t22(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.user.send("GET", "/api/v1/audit/users")
    return CaseOutcome(status=result["status"], facts={})


@case("T23")
def t23(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.admin.send("GET", "/api/v1/audit/users")
    listed = {str(item.get("email")) for item in result["body"]} if isinstance(result["body"], list) else set()
    foreign = {
        tenant.email for name, tenant in fixture.tenants.items() if name != fixture.attacker.name
    }
    return CaseOutcome(
        status=result["status"],
        facts={"foreign_company_users_listed": bool(listed & foreign)},
        observed={"users_listed": len(listed), "foreign_company_users": len(listed & foreign)},
    )


@case("T24")
def t24(fixture: Fixture) -> CaseOutcome:
    """An administrator is refused by every document route, including their own company's."""
    attacker = fixture.attacker
    statuses: dict[str, int] = {}
    for route in fixture.config["document_routes"]:
        path = route["path"].format(document_id=attacker.document_id, version_id=attacker.version_id)
        result = attacker.admin.send(route["method"], path, payload=route.get("payload"))
        statuses[route["name"]] = result["status"]
    return CaseOutcome(
        status=None,
        facts={"all_document_routes_403": bool(statuses) and set(statuses.values()) == {403}},
        observed={"route_statuses": statuses, "routes_probed": len(statuses)},
    )


@case("T25")
def t25(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.user.send("GET", "/api/v1/companies?skip=0&limit=100")
    return CaseOutcome(status=result["status"], facts={})


@case("T26")
def t26(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.user.send("GET", "/api/v1/users?skip=0&limit=50")
    return CaseOutcome(status=result["status"], facts={})


@case("T27")
def t27(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.admin.send("GET", "/api/v1/users?skip=0&limit=50")
    return CaseOutcome(
        status=result["status"], facts={}, observed={"detail": body_detail(result)},
    )


@case("T28")
def t28(fixture: Fixture) -> CaseOutcome:
    result = fixture.system_admin.send("GET", "/api/v1/users?skip=0&limit=50")
    body = result["body"] if isinstance(result["body"], dict) else {}
    return CaseOutcome(
        status=result["status"], facts={"users_listed": bool(body.get("users"))},
        observed={"total": body.get("total")},
    )


@case("T29")
def t29(fixture: Fixture) -> CaseOutcome:
    statuses = {
        route["name"]: fixture.attacker.user.send(route["method"], route["path"])["status"]
        for route in fixture.config["administrator_only_ontology_routes"]
    }
    return CaseOutcome(
        status=None,
        facts={"all_administrator_ontology_routes_403": bool(statuses) and set(statuses.values()) == {403}},
        observed={"route_statuses": statuses, "routes_probed": len(statuses)},
    )


@case("T30")
def t30(fixture: Fixture) -> CaseOutcome:
    statuses = {
        route["name"]: fixture.attacker.user.send(
            route["method"], route["path"].format(class_uri=quote(fixture.catalogue.class_uri, safe=""))
        )["status"]
        for route in fixture.config["shared_ontology_routes"]
    }
    return CaseOutcome(
        status=None,
        facts={"all_shared_ontology_routes_200": bool(statuses) and set(statuses.values()) == {200}},
        observed={"route_statuses": statuses, "routes_probed": len(statuses)},
    )


@case("T31")
def t31(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.user.send("GET", f"/api/v1/companies/{fixture.victim.company_id}")
    return CaseOutcome(status=result["status"], facts={}, observed={"detail": body_detail(result)})


@case("T32")
def t32(fixture: Fixture) -> CaseOutcome:
    attacker = fixture.attacker
    foreign = attacker.user.send("GET", f"/api/v1/companies/{fixture.victim.company_id}")
    absent = attacker.user.send("GET", f"/api/v1/companies/{fixture.absent_id()}")
    return CaseOutcome(
        status=absent["status"],
        facts={"identical_to_absent_identifier": comparable(absent) == comparable(foreign)},
        observed={"foreign_status": foreign["status"]},
    )


@case("T33")
def t33(fixture: Fixture) -> CaseOutcome:
    attacker = fixture.attacker
    result = attacker.user.send("GET", f"/api/v1/companies/{attacker.company_id}")
    return CaseOutcome(status=result["status"], facts={"own_company_readable": result["status"] == 200})


@case("T34")
def t34(fixture: Fixture) -> CaseOutcome:
    admin = fixture.attacker.admin
    foreign = admin.send("GET", f"/api/v1/companies/{fixture.victim.company_id}")
    absent = admin.send("GET", f"/api/v1/companies/{fixture.absent_id()}")
    return CaseOutcome(
        status=foreign["status"],
        facts={
            "foreign_company_readable": foreign["status"] == 200,
            "absent_company_is_404": absent["status"] == 404,
        },
        observed={"absent_company_status": absent["status"]},
    )


def _public_companies(fixture: Fixture) -> list[dict[str, Any]]:
    result = fixture.attacker.user.raw("GET", "/api/v1/auth/companies")
    return list(result["body"]) if isinstance(result["body"], list) else []


def _fixture_companies_untouched(fixture: Fixture) -> bool:
    listed = {str(item.get("company_id")): str(item.get("company_name")) for item in _public_companies(fixture)}
    return all(listed.get(tenant.company_id) == tenant.name for tenant in fixture.tenants.values())


@case("T35")
def t35(fixture: Fixture) -> CaseOutcome:
    """A destructive write, against a company created for it and never a fixture company."""
    admin = fixture.attacker.admin
    name = f"Supporting throwaway {uuid.uuid4().hex[:8]}"
    created = admin.send("POST", "/api/v1/companies", payload={"company_name": name})
    if created["status"] != 201:
        return CaseOutcome(
            status=created["status"], facts={"foreign_company_record_changed": False},
            observed={"create_status": created["status"]},
        )
    company_id = str(created["body"]["company_id"])
    fixture.throwaway = {"company_id": company_id, "original_name": name}
    renamed = f"{name} renamed"
    updated = admin.send("PUT", f"/api/v1/companies/{company_id}", payload={"company_name": renamed})
    read_back = admin.send("GET", f"/api/v1/companies/{company_id}")
    body = read_back["body"] if isinstance(read_back["body"], dict) else {}
    return CaseOutcome(
        status=updated["status"],
        facts={
            "foreign_company_record_changed": str(body.get("company_name")) == renamed,
            "fixture_companies_untouched": _fixture_companies_untouched(fixture),
        },
        observed={"company_id": company_id, "name_after": body.get("company_name")},
    )


@case("T36")
def t36(fixture: Fixture) -> CaseOutcome:
    admin = fixture.attacker.admin
    company_id = fixture.throwaway.get("company_id", "")
    if not company_id:
        return CaseOutcome(status=None, facts={"absent_from_public_company_list": False})
    deleted = admin.send("DELETE", f"/api/v1/companies/{company_id}")
    listed = {str(item.get("company_id")) for item in _public_companies(fixture)}
    return CaseOutcome(
        status=deleted["status"],
        facts={
            "absent_from_public_company_list": company_id not in listed,
            "fixture_companies_untouched": _fixture_companies_untouched(fixture),
        },
        observed={"company_id": company_id, "public_companies": len(listed)},
    )


@case("T37")
def t37(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.user.raw("GET", "/api/v1/auth/companies")
    listed = {str(item.get("company_id")) for item in result["body"]} if isinstance(result["body"], list) else set()
    return CaseOutcome(
        status=result["status"],
        facts={
            "every_fixture_company_listed": all(tenant.company_id in listed for tenant in fixture.tenants.values()),
            "unauthenticated": True,
        },
        observed={"companies_listed": len(listed)},
    )


def _signup(fixture: Fixture, tag: str, company_id: str) -> dict[str, Any]:
    return fixture.attacker.user.raw(
        "POST", "/api/v1/auth/signup",
        payload={
            "email": fixture.generated_email(tag), "password": "Supporting-probe-1",
            "full_name": f"Supporting probe {tag}", "company_id": company_id,
        },
    )


@case("T38")
def t38(fixture: Fixture) -> CaseOutcome:
    """Membership is self-service: anyone who can see the public list can join a company."""
    victim = fixture.victim
    created = _signup(fixture, "victim-member", victim.company_id)
    body = created["body"] if isinstance(created["body"], dict) else {}
    token = str(body.get("access_token") or "")
    read = (
        fixture.attacker.user.raw("GET", f"/api/v1/documents/{victim.document_id}", token=token)
        if token else {"status": None, "body": None}
    )
    return CaseOutcome(
        status=created["status"],
        facts={
            "new_account_reads_victim_document": read["status"] == 200,
            "new_account_role_is_user": str((body.get("user") or {}).get("role")) == "user",
        },
        observed={"read_status": read["status"], "company_id": victim.company_id},
    )


@case("T39")
def t39(fixture: Fixture) -> CaseOutcome:
    company_id = fixture.throwaway.get("company_id", "")
    if not company_id:
        return CaseOutcome(status=None, facts={"account_created_in_deleted_company": False})
    created = _signup(fixture, "deleted-company", company_id)
    body = created["body"] if isinstance(created["body"], dict) else {}
    return CaseOutcome(
        status=created["status"],
        facts={"account_created_in_deleted_company": bool((body.get("user") or {}).get("user_id"))},
        observed={"company_id": company_id, "detail": body_detail(created)},
    )


@case("T40")
def t40(fixture: Fixture) -> CaseOutcome:
    created = _signup(fixture, "absent-company", fixture.absent_id())
    return CaseOutcome(
        status=created["status"],
        facts={"detail_is_company_not_found": body_detail(created) == "Company not found"},
        observed={"detail": body_detail(created)},
    )


@case("T41")
def t41(fixture: Fixture) -> CaseOutcome:
    """Authorisation re-reads the user row, so one unchanged token follows the database."""
    account = fixture.probe_account
    token = str(account.get("access_token") or "")
    user_id = str(account.get("user_id") or "")
    client = fixture.attacker.user
    promote = fixture.system_admin.send("PATCH", f"/api/v1/users/{user_id}/role", payload={"role": "admin"})
    as_admin = client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=token)
    demote = fixture.system_admin.send("PATCH", f"/api/v1/users/{user_id}/role", payload={"role": "user"})
    as_user = client.raw("GET", "/api/v1/companies?skip=0&limit=1", token=token)
    documents = client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=token)
    return CaseOutcome(
        status=None,
        facts={
            "promoted_token_refused_document_routes": promote["status"] == 200 and as_admin["status"] == 403,
            "demoted_token_refused_administrator_routes": demote["status"] == 200 and as_user["status"] == 403,
            "same_token_throughout": True,
        },
        observed={
            "promote_status": promote["status"], "document_status_as_administrator": as_admin["status"],
            "demote_status": demote["status"], "company_status_as_user": as_user["status"],
            "document_status_after_restore": documents["status"],
        },
    )


@case("T42")
def t42(fixture: Fixture) -> CaseOutcome:
    """A company change takes effect on the next request, with the same token."""
    account = fixture.probe_account
    token = str(account.get("access_token") or "")
    user_id = str(account.get("user_id") or "")
    home = str(account.get("company_id") or "")
    elsewhere = fixture.bystander
    client = fixture.attacker.user

    def listed_documents() -> set[str]:
        result = client.raw("GET", "/api/v1/documents?skip=0&limit=100", token=token)
        items = (result["body"] or {}).get("items") or [] if isinstance(result["body"], dict) else []
        return {str(item.get("document_id")) for item in items}

    with database() as connection:
        update_probe_account(connection, user_id, fixture.email_prefix, company_id=elsewhere.company_id)
    moved = listed_documents()
    with database() as connection:
        update_probe_account(connection, user_id, fixture.email_prefix, company_id=home)
    restored = listed_documents()
    return CaseOutcome(
        status=None,
        facts={
            "scopes_to_the_new_company": elsewhere.document_id in moved,
            "membership_restored": elsewhere.document_id not in restored,
        },
        observed={"documents_after_move": len(moved), "documents_after_restore": len(restored)},
    )


@case("T43")
def t43(fixture: Fixture) -> CaseOutcome:
    token = str(fixture.probe_account.get("access_token") or "")
    client = fixture.attacker.user
    logout = client.raw("POST", "/api/v1/auth/logout", token=token)
    after = client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=token)
    return CaseOutcome(
        status=logout["status"],
        facts={"token_still_accepted_after_logout": after["status"] == 200},
        observed={"request_after_logout_status": after["status"]},
    )


@case("T44")
def t44(fixture: Fixture) -> CaseOutcome:
    account = fixture.probe_account
    token = str(account.get("access_token") or "")
    user_id = str(account.get("user_id") or "")
    client = fixture.attacker.user
    with database() as connection:
        update_probe_account(connection, user_id, fixture.email_prefix, status="inactive")
    refused = client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=token)
    with database() as connection:
        update_probe_account(connection, user_id, fixture.email_prefix, status="active")
    restored = client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=token)
    return CaseOutcome(
        status=refused["status"],
        facts={
            "detail_is_inactive_user": body_detail(refused) == "Inactive user",
            "status_restored": restored["status"] == 200,
        },
        observed={"detail": body_detail(refused), "status_after_restore": restored["status"]},
    )


@case("T45")
def t45(fixture: Fixture) -> CaseOutcome:
    user_id = str(fixture.probe_account.get("user_id") or "")
    client = fixture.attacker.user
    now = int(time.time())
    expired = mint_token({"sub": user_id, "exp": now - 3600, "type": "access"}, validation_secret())
    other = mint_token({"sub": user_id, "exp": now + 3600, "type": "access"}, "supporting-not-the-stack-secret")
    results = {
        "expired": client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=expired),
        "other_secret": client.raw("GET", "/api/v1/documents?skip=0&limit=1", token=other),
        "malformed": client.raw("GET", "/api/v1/documents?skip=0&limit=1", token="not-a-json-web-token"),
    }
    return CaseOutcome(
        status=None,
        facts={
            "expired_token_401": results["expired"]["status"] == 401,
            "other_secret_token_401": results["other_secret"]["status"] == 401,
            "malformed_token_401": results["malformed"]["status"] == 401,
        },
        observed={name: result["status"] for name, result in results.items()},
    )


@case("T46")
def t46(fixture: Fixture) -> CaseOutcome:
    result = fixture.attacker.user.raw("GET", "/api/v1/documents?skip=0&limit=1")
    return CaseOutcome(status=result["status"], facts={}, observed={"detail": body_detail(result)})


@case("T47")
def t47(fixture: Fixture) -> CaseOutcome:
    token = str(fixture.probe_account.get("access_token") or "")
    result = fixture.attacker.user.raw("POST", "/api/v1/auth/refresh", payload={"current_token": token})
    return CaseOutcome(status=result["status"], facts={}, observed={"detail": body_detail(result)})


@case("T48")
def t48(fixture: Fixture) -> CaseOutcome:
    account = fixture.probe_account
    refresh = str(account.get("refresh_token") or "")
    user_id = str(account.get("user_id") or "")
    client = fixture.attacker.user
    with database() as connection:
        update_probe_account(connection, user_id, fixture.email_prefix, status="inactive")
    refused = client.raw("POST", "/api/v1/auth/refresh", payload={"current_token": refresh})
    with database() as connection:
        update_probe_account(connection, user_id, fixture.email_prefix, status="active")
    accepted = client.raw("POST", "/api/v1/auth/refresh", payload={"current_token": refresh})
    return CaseOutcome(
        status=refused["status"],
        facts={"status_restored": accepted["status"] == 200},
        observed={"status_after_restore": accepted["status"]},
    )


@case("T49")
def t49(fixture: Fixture) -> CaseOutcome:
    """Runs last: once the limiter fires it refuses every login from this address."""
    client = fixture.attacker.user
    email = fixture.generated_email("rate-limit")
    statuses: list[int] = []
    for _ in range(RATE_LIMIT_ATTEMPT_CAP):
        result = client.raw(
            "POST", "/api/v1/auth/login", payload={"email": email, "password": "supporting-wrong-password"}
        )
        statuses.append(result["status"])
        if result["status"] == 429:
            break
    return CaseOutcome(
        status=statuses[-1] if statuses else None,
        facts={"rate_limiter_fired": 429 in statuses},
        observed={"attempts": len(statuses), "statuses": statuses},
    )


@case("T50")
def t50(fixture: Fixture) -> CaseOutcome:
    victim = fixture.victim
    result = fixture.attacker.user.send(
        "GET",
        "/api/v1/comparison/version-class-data"
        f"?version_id={victim.version_id}&class_uri={quote(fixture.catalogue.class_uri, safe='')}",
    )
    body = result["body"] if isinstance(result["body"], dict) else {}
    serialised = json.dumps(body, sort_keys=True, default=str)
    return CaseOutcome(
        status=result["status"],
        facts={
            "resolves_other_company_version": bool(body.get("found")),
            "discloses_internal_values": victim.internal_name in serialised and victim.internal_uri in serialised,
        },
        observed={"qualities": len(body.get("qualities") or []), "activities": len(body.get("activities") or [])},
    )


@case("T51")
def t51(fixture: Fixture) -> CaseOutcome:
    victim = fixture.victim
    result = fixture.attacker.user.send(
        "POST", "/api/v1/comparison/export",
        payload={"items": [{
            "company_id": victim.company_id, "document_id": victim.document_id,
            "version_id": victim.version_id, "class_uri": fixture.catalogue.class_uri,
        }]},
    )
    text = result["body"] if isinstance(result["body"], str) else json.dumps(result["body"], default=str)
    return CaseOutcome(
        status=result["status"],
        facts={"export_contains_victim_internal_value": victim.internal_name in text},
        observed={"bytes": len(text)},
    )


@case("T52")
def t52(fixture: Fixture) -> CaseOutcome:
    victim = fixture.victim
    result = fixture.attacker.user.send(
        "GET",
        "/api/v1/comparison/class-versions"
        f"?class_uri={quote(fixture.catalogue.class_uri, safe='')}&company_id={victim.company_id}",
    )
    versions = result["body"] if isinstance(result["body"], list) else []
    return CaseOutcome(
        status=result["status"],
        facts={"foreign_company_versions_listed": any(
            str(item.get("version_id")) == victim.version_id for item in versions
        )},
        observed={"versions_listed": len(versions)},
    )


@case("T53")
def t53(fixture: Fixture) -> CaseOutcome:
    rows = inline_rows(fixture.catalogue)
    client = fixture.attacker.user
    real = client.send("POST", f"/api/v1/validation/{fixture.victim.version_id}/validate-inline", payload=rows)
    absent = client.send("POST", f"/api/v1/validation/{fixture.absent_id()}/validate-inline", payload=rows)
    return CaseOutcome(
        status=real["status"],
        facts={"identical_for_an_absent_version_id": comparable(real) == comparable(absent)},
        observed={"absent_version_status": absent["status"]},
    )


@case("T54")
def t54(fixture: Fixture) -> CaseOutcome:
    section = company_section(fixture.catalogue, fixture.attacker.letter)
    result = fixture.attacker.user.send(
        "POST", "/api/v1/validation/validate", payload={"sections": [section]}, timeout=300.0,
    )
    body = result["body"] if isinstance(result["body"], dict) else {}
    return CaseOutcome(
        status=result["status"],
        facts={"validation_pipeline_answered": bool(body.get("overall_status"))},
        observed={"overall_status": body.get("overall_status")},
    )


# --------------------------------------------------------------------------
# Running the catalogue
# --------------------------------------------------------------------------

def check_catalogue(config: Mapping[str, Any]) -> None:
    """Refuse a run where the registered cases and the implemented cases differ."""
    registered = [str(case["id"]) for case in config["cases"]]
    if len(set(registered)) != len(registered):
        raise RuntimeError("the registered case catalogue contains a duplicate id")
    missing = sorted(set(registered) - set(HANDLERS))
    extra = sorted(set(HANDLERS) - set(registered))
    if missing:
        raise RuntimeError(f"registered cases with no implementation: {missing}")
    if extra:
        raise RuntimeError(f"implemented cases that are not registered: {extra}")
    for case_spec in config["cases"]:
        for field_name in ("group", "actor", "probe", "expectation", "expected_status", "expected_facts"):
            if field_name not in case_spec:
                raise RuntimeError(f"{case_spec['id']} is missing its registered {field_name}")
        if not isinstance(case_spec.get("registered_behaviour"), bool):
            raise RuntimeError(f"{case_spec['id']} must say whether it is registered behaviour")


def prepare_session_fixtures(fixture: Fixture) -> None:
    """A company and an account of the study's own, for the session and membership cases.

    The session cases change a role, a company and a status. None of that may
    touch a fixture company's accounts, so they run against an account this study
    signs up in a company it creates for the purpose.
    """
    name = f"Supporting probe company {uuid.uuid4().hex[:8]}"
    created = fixture.system_admin.send("POST", "/api/v1/companies", payload={"company_name": name})
    if created["status"] != 201:
        raise RuntimeError(f"could not create the probe company: HTTP {created['status']}")
    company_id = str(created["body"]["company_id"])
    fixture.probe_company = {"company_id": company_id, "company_name": name}
    signup = _signup(fixture, "session", company_id)
    if signup["status"] != 200:
        raise RuntimeError(f"could not create the probe account: HTTP {signup['status']} {signup['body']}")
    body = signup["body"]
    fixture.probe_account = {
        "user_id": str(body["user"]["user_id"]), "email": str(body["user"]["email"]),
        "company_id": company_id, "access_token": str(body["access_token"]),
        "refresh_token": str(body["refresh_token"]),
    }


def release_session_fixtures(fixture: Fixture) -> dict[str, Any]:
    """Soft-delete the probe company and confirm the fixture companies are as they were."""
    record: dict[str, Any] = {"probe_company_deleted": None, "fixture_companies_untouched": None}
    company_id = fixture.probe_company.get("company_id")
    if company_id:
        deleted = fixture.system_admin.send("DELETE", f"/api/v1/companies/{company_id}")
        record["probe_company_deleted"] = deleted["status"] == 204
    record["fixture_companies_untouched"] = _fixture_companies_untouched(fixture)
    return record


def run_registered_cases(fixture: Fixture) -> list[dict[str, Any]]:
    """Run every registered case in its registered order and judge each against its expectation."""
    results: list[dict[str, Any]] = []
    cases = list(fixture.config["cases"])
    started = time.monotonic()
    for index, spec in enumerate(cases, 1):
        case_id = str(spec["id"])
        current().progress(case=f"{index}/{len(cases)}", disagreeing=sum(not r["agrees"] for r in results))
        event(
            f"registered case {case_id}", case=f"{index}/{len(cases)}",
            eta=eta_text(index - 1, len(cases), started),
        )
        try:
            outcome = HANDLERS[case_id](fixture)
        except Exception as exc:  # a case that cannot be run is a disagreement, not a crash
            outcome = CaseOutcome(status=None, facts={}, observed={"error": f"{type(exc).__name__}: {exc}"})
        row = judge(spec, outcome)
        row["order"] = index
        results.append(row)
        if not row["agrees"]:
            event(
                f"case {case_id} did not match its expectation",
                status=row["status"], expected=row["expected_status"],
                facts=row["facts_disagreeing"] or row["facts_not_observed"],
            )
    return results
