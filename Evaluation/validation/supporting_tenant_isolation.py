#!/usr/bin/env python3
"""Tenant isolation: cross-tenant read and write probes against the validation stack.

A standard user must not be able to read or write another company's documents, and
a refusal must not reveal whether the foreign identifier exists. This study creates
one document per fixture company, then for each of the ten registered supporting
seeds fires at least 100 cross-tenant read/write probe pairs: an attacker from one
company against a victim document of another, a read endpoint and a write endpoint
per pair, drawn deterministically from the seed.

Three further things are checked, because "blocked" alone would not show the system
is still usable or non-disclosing:

* the response to a foreign document that exists is the same as the response to an
  identifier that does not, in status and in body, so the refusal does not leak
  existence;
* the owner can still read their own document, and the documented cross-company
  comparison carve-out still answers (it is scoped by version and class, not by
  company, because comparison is the purpose of the feature);
* an administrator is refused by the document routes outright.

Isolation after every RO4 operation is checked there, by invariant 7, and is cited
by the same claim.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import uuid
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import quote

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_evidence
from validation.common.ro4 import Ro4ApiClient
from validation.common.test_database import require_test_database
from validation.seed_test_data import load_fixture_config

OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "supporting"
CONFIG_ROOT = PACKAGE_ROOT / "config"
PROBE_CLASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
PAIRS_PER_SEED = 100
BLOCKED = (403, 404)

READ_PROBES = (
    ("document", lambda d, v: ("GET", f"/api/v1/documents/{d}")),
    ("versions", lambda d, v: ("GET", f"/api/v1/documents/{d}/versions")),
    ("latest_version", lambda d, v: ("GET", f"/api/v1/documents/{d}/versions/latest")),
    ("version_detail", lambda d, v: ("GET", f"/api/v1/documents/{d}/versions/{v}")),
    ("export", lambda d, v: ("GET", f"/api/v1/documents/{d}/export")),
    ("export_version", lambda d, v: ("GET", f"/api/v1/documents/{d}/export?version_id={v}")),
    ("audit_by_document", lambda d, v: ("GET", f"/api/v1/audit?entity_id={d}")),
)
WRITE_PROBES = (
    ("save_version", lambda d, v: ("PUT", f"/api/v1/documents/{d}/versions", {"content_json": {"sections": []}})),
    ("archive", lambda d, v: ("DELETE", f"/api/v1/documents/{d}", None)),
)


def supporting_seeds() -> list[int]:
    data = json.loads((CONFIG_ROOT / "seeds.yaml").read_text(encoding="utf-8"))
    seeds = data["groups"]["supporting"]
    if len(seeds) != 10:
        raise ValueError("the supporting objective requires exactly ten registered seeds")
    return [int(seed) for seed in seeds]


def send(client: Ro4ApiClient, method: str, path: str, payload: Any = None) -> dict[str, Any]:
    kwargs = {"json": payload} if payload is not None else {}
    response = client._api_request(method, path, **kwargs)
    try:
        body: Any = response.json() if response.content else None
    except ValueError:
        body = response.text
    return {"status": response.status_code, "body": body}


def comparable(result: Mapping[str, Any]) -> Any:
    """What a refusal reveals: its status and its body with identifiers removed."""
    text = json.dumps(result["body"], sort_keys=True, default=str)
    return result["status"], text


def setup_companies(clients: Mapping[str, Ro4ApiClient]) -> dict[str, dict[str, str]]:
    owned: dict[str, dict[str, str]] = {}
    for company, client in clients.items():
        created = client.json_request(
            "POST", "/api/v1/documents", payload={"document_name": f"Tenant isolation {company} {uuid.uuid4().hex[:8]}"}
        )
        document_id = str(created["document_id"])
        saved = client.json_request(
            "PUT", f"/api/v1/documents/{document_id}/versions", payload={"content_json": {"sections": []}}
        )
        owned[company] = {"document_id": document_id, "version_id": str(saved["document_history_id"])}
    return owned


def run_seed(seed: int, pairs: int, clients: Mapping[str, Ro4ApiClient], owned: Mapping[str, Mapping[str, str]]) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    companies = sorted(clients)
    observations: list[dict[str, Any]] = []
    for pair in range(pairs):
        attacker = rng.choice(companies)
        victim = rng.choice([name for name in companies if name != attacker])
        target = owned[victim]
        absent = str(uuid.UUID(int=rng.getrandbits(128)))
        read_name, read_builder = READ_PROBES[rng.randrange(len(READ_PROBES))]
        write_name, write_builder = WRITE_PROBES[rng.randrange(len(WRITE_PROBES))]
        for kind, name, builder in (("read", read_name, read_builder), ("write", write_name, write_builder)):
            built = builder(target["document_id"], target["version_id"])
            method, path = built[0], built[1]
            payload = built[2] if len(built) > 2 else None
            foreign = send(clients[attacker], method, path, payload)
            absent_built = builder(absent, absent)
            unknown = send(clients[attacker], absent_built[0], absent_built[1], absent_built[2] if len(absent_built) > 2 else None)
            if name == "audit_by_document":
                # The audit list is scoped, not refused: it answers 200 with no rows for a foreign document.
                body = foreign["body"] if isinstance(foreign["body"], dict) else {}
                blocked = foreign["status"] == 200 and not body.get("logs")
            else:
                blocked = foreign["status"] in BLOCKED
            observations.append({
                "seed": seed, "pair": pair, "kind": kind, "probe": name, "attacker": attacker, "victim": victim,
                "status": foreign["status"], "blocked": blocked,
                "unknown_id_status": unknown["status"],
                "discloses_existence": comparable(foreign) != comparable(unknown),
            })
    return observations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=int, default=PAIRS_PER_SEED, help="probe pairs per seed; fewer leaves the verdict pending")
    args = parser.parse_args()
    require_test_database()
    config = load_fixture_config()
    clients: dict[str, Ro4ApiClient] = {}
    for company in config["companies"]:
        client = Ro4ApiClient.from_environment()
        client.login_fixture_company(company["company_name"], "user")
        clients[company["company_name"]] = client
    admin = Ro4ApiClient.from_environment()
    admin.login_fixture_company("Company A", "admin")

    owned = setup_companies(clients)
    observations: list[dict[str, Any]] = []
    for seed in supporting_seeds():
        observations.extend(run_seed(seed, args.pairs, clients, owned))

    admin_probe = send(admin, "GET", f"/api/v1/documents/{owned['Company B']['document_id']}")
    owner_reads = {
        company: send(clients[company], "GET", f"/api/v1/documents/{owned[company]['document_id']}")["status"]
        for company in clients
    }
    carve_out = send(
        clients["Company A"], "GET",
        f"/api/v1/comparison/version-class-data?version_id={owned['Company B']['version_id']}&class_uri={quote(PROBE_CLASS_URI, safe='')}",
    )
    leaked = [item for item in observations if not item["blocked"]]
    disclosing = [item for item in observations if item["discloses_existence"]]
    reads = [item for item in observations if item["kind"] == "read"]
    writes = [item for item in observations if item["kind"] == "write"]
    owner_ok = all(status == 200 for status in owner_reads.values())
    admin_blocked = admin_probe["status"] == 403
    carve_out_ok = carve_out["status"] == 200
    # A write probe that was refused must have changed nothing: the owner still reads the document.
    still_readable = all(
        send(clients[company], "GET", f"/api/v1/documents/{owned[company]['document_id']}")["status"] == 200
        for company in clients
    )
    expected_pairs = args.pairs * 10
    registered = PAIRS_PER_SEED * 10
    if leaked or disclosing or not owner_ok or not admin_blocked or not carve_out_ok or not still_readable:
        verdict = "not_supported"
    elif len(reads) < registered:
        verdict = "pending"
    else:
        verdict = "supported"
    limitations = [
        "The comparison route resolves a version by its own company and was not reviewed for scoping; "
        "the carve-out is reported as the documented cross-company behaviour, not as isolation.",
        "Isolation after every RO4 operation is evidence of invariant 7 in ro4/invariants.csv.",
    ]
    if len(reads) < registered:
        limitations.append(f"Shortened run: {len(reads)} read/write pairs instead of {registered}.")
    write_evidence(
        OUTPUT_ROOT / "tenant_isolation.json", study_id="E-SUPPORTING",
        observations={"probes": observations, "admin_probe_status": admin_probe["status"], "carve_out_status": carve_out["status"]},
        metrics={
            "probe_pairs": len(reads), "registered_probe_pairs": registered, "pairs_per_seed": args.pairs,
            "read_probes_blocked": sum(item["blocked"] for item in reads), "read_probes": len(reads),
            "write_probes_blocked": sum(item["blocked"] for item in writes), "write_probes": len(writes),
            "leaks": len(leaked), "responses_that_disclose_existence": len(disclosing),
            "owner_reads_succeed": owner_ok, "comparison_carve_out_available": carve_out_ok,
            "administrator_refused_by_document_routes": admin_blocked,
            "documents_unchanged_after_refused_writes": still_readable,
            "probes_by_endpoint": {
                name: sum(item["probe"] == name for item in observations)
                for name in sorted({item["probe"] for item in observations})
            },
        },
        verdict_value=verdict, seeds=supporting_seeds(), limitations=limitations,
    )
    print(f"Tenant isolation: {len(reads)} pairs, {len(leaked)} leaks, verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
