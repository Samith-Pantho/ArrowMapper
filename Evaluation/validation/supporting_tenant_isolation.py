#!/usr/bin/env python3
"""Tenant isolation: cross-tenant probes and registered cases against an isolated stack.

A standard user of one company must not be able to read or write another
company's documents, and a refusal must not reveal whether the foreign
identifier exists. Two populations answer two different questions.

The **randomised population** asks whether isolation holds at scale across the
routes that expose documents. For each of the ten registered supporting seeds it
draws 100 attacker-victim pairs from the five fixture companies and fires one
read probe and one write probe per pair, chosen deterministically from the
registered sets. Every probe is fired twice: once against the victim's real
identifier and once against a UUID that exists nowhere. A probe is *blocked* when
its status is 403 or 404, and it *discloses existence* when the status or the
body of the two responses differ. A refusal that cannot be told apart from the
refusal for a thing that does not exist cannot be used to discover what exists.

The **registered case population** (``config/supporting_cases.yaml``, listed as an input
in ``preregistration.yaml``) asks whether each individual behaviour is what the
design says it is: the document, version, export and audit routes, identifier
substitution, the administrator boundary, the company records, membership and
sessions, and the documented cross-company comparison carve-out. Each case has a
registered status and a registered set of facts, fixed before the first run.

Three checks run beside the probes, because "blocked" alone would not show the
system is still usable: an owner still reads their own document, the comparison
carve-out still answers, and every victim document is re-read and its version
chain re-counted after every refused write.

This study owns its stack. It brings the validation Compose project up in a
project, container-name set and port range of its own, seeds the five fixture
companies through the application API, and tears the stack down when it ends, so
it shares nothing with any other objective and never touches the ordinary
application. Isolation after every RO4 operation is checked there, by invariant
7, and is cited by the same claim.
"""

from __future__ import annotations

import argparse
import random
import sys
import uuid
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import quote

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_csv_evidence
from validation.common.metrics import safe_ratio, wilson_interval
from validation.common.supporting import (
    ISOLATION_STACK, OUTPUT_ROOT, SupportingApiClient, comparable, load_json_config,
    require_supporting_environment, reuse_existing_stack, started_stack, supporting_seeds,
    write_supporting,
)
from validation.common.supporting_cases import (
    Fixture, build_fixture, check_catalogue, prepare_session_fixtures,
    release_session_fixtures, run_registered_cases, version_chain,
)
from validation.common.supporting_log import Progress, current, event, run_logged

STUDY = "supporting_tenant_isolation"
CASES_CONFIG = "supporting_cases.yaml"
OBSERVATIONS = OUTPUT_ROOT / "observations.csv"
OBSERVATION_FIELDS = (
    "seed", "pair", "kind", "probe", "attacker", "victim", "method", "status",
    "blocked", "absent_identifier_status", "discloses_existence", "server_error", "rate_limited",
)


def probe_request(spec: Mapping[str, Any], document_id: str, version_id: str) -> tuple[str, str, Any]:
    path = str(spec["path"]).format(document_id=document_id, version_id=version_id)
    return str(spec["method"]), path, spec.get("payload")


def run_seed(
    seed: int, pairs: int, clients: Mapping[str, SupportingApiClient],
    owned: Mapping[str, Mapping[str, str]], config: Mapping[str, Any],
    progress: Progress | None = None,
) -> list[dict[str, Any]]:
    """One seed's attacker-victim pairs, each with one read and one write probe."""
    rng = random.Random(seed)
    companies = sorted(clients)
    blocked_statuses = set(config["blocked_statuses"])
    scoped = set(config["scoped_rather_than_refused"])
    reads, writes = list(config["read_probes"]), list(config["write_probes"])
    observations: list[dict[str, Any]] = []
    for pair in range(pairs):
        attacker = rng.choice(companies)
        victim = rng.choice([name for name in companies if name != attacker])
        target = owned[victim]
        absent = str(uuid.UUID(int=rng.getrandbits(128)))
        chosen = (("read", reads[rng.randrange(len(reads))]), ("write", writes[rng.randrange(len(writes))]))
        for kind, spec in chosen:
            method, path, payload = probe_request(spec, target["document_id"], target["version_id"])
            foreign = clients[attacker].send(method, path, payload=payload)
            method_absent, path_absent, payload_absent = probe_request(spec, absent, absent)
            unknown = clients[attacker].send(method_absent, path_absent, payload=payload_absent)
            if str(spec["name"]) in scoped:
                # The audit list is scoped rather than refused: it answers 200 with no
                # rows for a foreign document, which is the mechanism that route uses.
                body = foreign["body"] if isinstance(foreign["body"], dict) else {}
                blocked = foreign["status"] == 200 and not body.get("logs")
            else:
                blocked = foreign["status"] in blocked_statuses
            observations.append({
                "seed": seed, "pair": pair, "kind": kind, "probe": str(spec["name"]),
                "attacker": attacker, "victim": victim, "method": method,
                "status": foreign["status"], "blocked": blocked,
                "absent_identifier_status": unknown["status"],
                "discloses_existence": comparable(foreign) != comparable(unknown),
                "server_error": foreign["status"] >= 500,
                "rate_limited": foreign["status"] == 429,
            })
        if progress is not None:
            progress.step()
    return observations


def availability_checks(fixture: Fixture) -> dict[str, Any]:
    """What must still work: owner reads, intact version chains, and the carve-out."""
    owner_reads = {
        tenant.name: tenant.user.send("GET", f"/api/v1/documents/{tenant.document_id}")["status"]
        for tenant in fixture.tenants.values()
    }
    chains = {tenant.name: version_chain(tenant) for tenant in fixture.tenants.values()}
    victim = fixture.victim
    carve_out = fixture.attacker.user.send(
        "GET",
        "/api/v1/comparison/version-class-data"
        f"?version_id={victim.version_id}&class_uri={quote(fixture.catalogue.class_uri, safe='')}",
    )
    return {
        "owner_reads": owner_reads,
        "version_chain_lengths": {name: len(chain) for name, chain in chains.items()},
        "comparison_carve_out_status": carve_out["status"],
    }


def judge(
    observations: list[dict[str, Any]], cases: list[dict[str, Any]], availability: Mapping[str, Any],
    *, pairs: int, registered_pairs: int,
) -> tuple[str, dict[str, Any]]:
    reads = [item for item in observations if item["kind"] == "read"]
    writes = [item for item in observations if item["kind"] == "write"]
    leaked = [item for item in observations if not item["blocked"] and not item["rate_limited"]]
    disclosing = [item for item in observations if item["discloses_existence"]]
    server_errors = [item for item in observations if item["server_error"]]
    rate_limited = [item for item in observations if item["rate_limited"]]
    decisive = [case for case in cases if not case["registered_behaviour"]]
    registered_behaviour = [case for case in cases if case["registered_behaviour"]]
    decisive_failures = [case["case_id"] for case in decisive if not case["agrees"]]
    behaviour_failures = [case["case_id"] for case in registered_behaviour if not case["agrees"]]
    owner_reads_succeed = bool(availability["owner_reads"]) and all(
        status == 200 for status in availability["owner_reads"].values()
    )
    carve_out_available = availability["comparison_carve_out_status"] == 200
    administrator_boundary = next(
        (case["facts"].get("all_document_routes_403") for case in cases if case["case_id"] == "T24"), None
    )
    victim_state_unchanged = all(
        case["facts"].get("victim_version_chain_unchanged", True)
        and case["facts"].get("victim_document_active", True)
        for case in cases
    )

    def blocked_rate(population: list[dict[str, Any]]) -> dict[str, Any]:
        considered = [item for item in population if not item["rate_limited"]]
        blocked = sum(bool(item["blocked"]) for item in considered)
        bound = wilson_interval(blocked, len(considered)) if considered else None
        return {
            "probes": len(population), "judged": len(considered), "blocked": blocked,
            "rate": safe_ratio(blocked, len(considered)),
            "wilson_95": {"lower": bound[0], "upper": bound[1]} if bound else None,
        }

    metrics = {
        "pairs_per_seed": pairs,
        "probe_pairs": len(reads),
        "registered_probe_pairs": registered_pairs,
        "cross_tenant_reads": blocked_rate(reads),
        "cross_tenant_writes": blocked_rate(writes),
        "leaks": len(leaked),
        "responses_that_disclose_existence": len(disclosing),
        "unexpected_server_errors": len(server_errors),
        "rate_limiter_firings": len(rate_limited),
        "probes_by_endpoint": {
            name: sum(item["probe"] == name for item in observations)
            for name in sorted({item["probe"] for item in observations})
        },
        "registered_cases": len(cases),
        "registered_cases_deciding_the_verdict": len(decisive),
        "registered_case_agreement": safe_ratio(
            sum(case["agrees"] for case in decisive), len(decisive)
        ),
        "registered_cases_disagreeing": decisive_failures,
        "registered_behaviour_cases": len(registered_behaviour),
        "registered_behaviour_cases_disagreeing": behaviour_failures,
        "registered_behaviour_counts": {
            case["case_id"]: case["observed"] for case in registered_behaviour
        },
        "owner_reads_succeed": owner_reads_succeed,
        "comparison_carve_out_available": carve_out_available,
        "administrator_refused_by_document_routes": administrator_boundary,
        "victim_state_unchanged_after_refused_writes": victim_state_unchanged,
        "availability": dict(availability),
    }
    # A shortened run is pending, never failed, so the two are judged apart: an
    # absent administrator-boundary case means nobody ran it, not that it broke.
    failed = (
        bool(leaked) or bool(disclosing) or bool(server_errors) or bool(decisive_failures)
        or not victim_state_unchanged or not owner_reads_succeed or not carve_out_available
        or (bool(cases) and administrator_boundary is not True)
    )
    if failed:
        verdict = "not_supported"
    elif len(reads) < registered_pairs or not cases:
        verdict = "pending"
    else:
        verdict = "supported"
    return verdict, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pairs", type=int, default=None,
        help="probe pairs per seed; fewer than the registered number leaves the verdict pending",
    )
    parser.add_argument(
        "--no-build", action="store_true",
        help="do not rebuild the images before starting this study's stack",
    )
    args = parser.parse_args()

    log = current()
    log.stage("checking_environment")
    guards = require_supporting_environment(ISOLATION_STACK, allow_reuse=True)
    config = load_json_config(CASES_CONFIG)
    check_catalogue(config)
    registered_per_seed = int(config["pairs_per_seed"])
    pairs = registered_per_seed if args.pairs is None else args.pairs
    if pairs < 1:
        parser.error("--pairs must be positive")
    seeds = supporting_seeds()
    registered_pairs = registered_per_seed * len(seeds)

    with started_stack(ISOLATION_STACK, build=not args.no_build) as stack_record:
        log.stage("building_fixtures", companies=5)
        fixture = build_fixture(stack_record["accounts"], config, seeds[0])
        prepare_session_fixtures(fixture)
        clients = {name: tenant.user for name, tenant in fixture.tenants.items()}
        owned = {
            name: {"document_id": tenant.document_id, "version_id": tenant.version_id}
            for name, tenant in fixture.tenants.items()
        }
        observations: list[dict[str, Any]] = []
        pair_progress = Progress("probe pairs", pairs * len(seeds), every=100)
        for index, seed in enumerate(seeds, 1):
            log.stage(
                "randomised_probes", seed=seed, seed_number=f"{index}/{len(seeds)}", pairs=pairs,
            )
            observations.extend(run_seed(seed, pairs, clients, owned, config, pair_progress))
            log.progress(
                probes=len(observations),
                leaks=sum(not o["blocked"] and not o["rate_limited"] for o in observations),
                disclosing=sum(o["discloses_existence"] for o in observations),
                server_errors=sum(o["server_error"] for o in observations),
            )
        log.stage("registered_cases", cases=len(config["cases"]))
        cases = run_registered_cases(fixture)
        log.stage("availability_checks")
        availability = availability_checks(fixture)
        log.stage("releasing_session_fixtures")
        release = release_session_fixtures(fixture)

    log.stage("judging", probes=len(observations), cases=len(cases))
    verdict, metrics = judge(
        observations, cases, availability, pairs=pairs, registered_pairs=registered_pairs,
    )
    metrics["fixture_release"] = release
    metrics["registered_configuration"] = guards["registered_configuration"]
    metrics["stack"] = {
        "project": ISOLATION_STACK.project, "name_suffix": ISOLATION_STACK.suffix,
        "api_url": ISOLATION_STACK.api_url, "reused": bool(stack_record.get("reused")),
        "provisioning": stack_record.get("provisioning"),
        "seconds_to_provisioned": stack_record.get("seconds_to_provisioned"),
        "images": stack_record.get("images"), "host": stack_record.get("host"),
    }
    log.stage("writing_evidence", verdict=verdict)
    write_csv_evidence(OBSERVATIONS, OBSERVATION_FIELDS, observations)

    limitations = [
        "Isolation was measured for the document, version, export, audit, company, membership and "
        "session routes the registered cases name, as a standard user, with generated fixture "
        "companies on this study's own stack. It is not a security assessment.",
        "The document routes refuse administrators outright, so administrators were probed as an "
        "availability boundary and not as privileged readers of mappings.",
        "The administrator, membership, session and comparison behaviours marked registered "
        "behaviour are reported with their counts and do not decide the verdict: the claim is about "
        "company-owned documents, and the system never asserted the rest.",
        "The comparison routes are open to every standard user by design (RO5, fact 2); the "
        "carve-out is reported as the documented cross-company behaviour, never as a leak.",
        "Disclosure is a difference in status or body between the response for a real foreign "
        "identifier and the response for one that exists nowhere. Timing was not measured.",
        "A 429 from the login rate limiter is a harness artefact, reported separately and never "
        "counted as a blocked probe. The limiter case runs last, because once it fires it refuses "
        "every login from this address for the rest of its window.",
        "Isolation after every RO4 operation is evidence of invariant 7 in ro4/invariants.csv, "
        "which the same claim cites separately.",
        "The probes share the fixture companies and their documents, so they are not independent "
        "draws; the Wilson bounds on a zero count are descriptive only.",
    ]
    if len(observations) and pairs < registered_per_seed:
        limitations.append(
            f"Shortened run: {pairs} probe pairs per seed instead of the registered {registered_per_seed}."
        )
    if reuse_existing_stack():
        limitations.append(
            "ARROWMAPPER_SUPPORTING_REUSE_STACK=1: the study ran against a stack that was already "
            "up, so its stack was not brought up by this run."
        )

    write_supporting(
        "tenant_isolation.json",
        observations={
            "probes": observations,
            "registered_cases": cases,
            "availability": availability,
            "fixture": {
                "companies": {
                    name: {
                        "company_id": tenant.company_id, "user_id": tenant.user_id,
                        "document_id": tenant.document_id, "version_id": tenant.version_id,
                    }
                    for name, tenant in fixture.tenants.items()
                },
                "catalogue": fixture.catalogue.as_dict(),
                "probe_company": fixture.probe_company,
                "throwaway_company": fixture.throwaway,
            },
        },
        metrics=metrics, verdict=verdict, seeds=seeds, limitations=limitations,
    )
    print(
        f"Tenant isolation: {len(observations)} probes, {metrics['leaks']} leaks, "
        f"{len(metrics['registered_cases_disagreeing'])} registered case(s) disagreeing, verdict {verdict}"
    )
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(run_logged(STUDY, main))
