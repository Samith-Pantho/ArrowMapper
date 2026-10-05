#!/usr/bin/env python3
"""High-volume string differential for the RFC 3987 validation layer."""

from __future__ import annotations

import os
import random
import re
import string
import sys
from pathlib import Path
from typing import Any, Iterator

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_evidence
from validation.common.ro1 import registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro3 import load_catalogue
from validation.common.ro3_oracle import is_rfc3987_iri


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
SHACL_ENVELOPE = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*:[^ <>"{}|\\^`]*$', re.DOTALL)


def generated_strings(level: int, count: int, seed: int) -> Iterator[str]:
    rng = random.Random(seed ^ (level * 0x9E3779B1))
    schemes = ("http", "https", "urn", "doi", "file", "custom+v1")
    hosts = ("example.test", "sub.example.test", "127.0.0.1", "[2001:db8::1]", "")
    segments = ("alpha", "b%20c", "mått", "x_y", "~user", "")
    delimiters = (":", "/", "?", "#", "%", "@", "[", "]", " ")
    for index in range(count):
        if level == 1:
            value = "".join(rng.choice(string.printable[:95]) for _ in range(rng.randint(0, 60)))
        elif level == 2:
            value = "".join(rng.choice(schemes + hosts + segments + delimiters) for _ in range(rng.randint(1, 8)))
        elif level == 3:
            scheme = rng.choice(schemes)
            if scheme in {"urn", "doi"}:
                value = f"{scheme}:{rng.choice(segments) or 'id'}:{rng.randrange(1_000_000)}"
            else:
                host = rng.choice(hosts[:-1])
                path = "/".join(rng.choice(segments) for _ in range(rng.randint(0, 4)))
                value = f"{scheme}://{host}/{path}"
                if rng.random() < 0.3:
                    value += f"?q={rng.choice(segments)}"
                if rng.random() < 0.3:
                    value += f"#f{rng.randrange(100)}"
        elif level == 7:
            value = f"https://company.example.test/ontology/quality/{index:08x}"
        else:
            raise ValueError(f"unsupported IRI generation level: {level}")
        if index % 10 == 9 and value:
            # McKeeman-style nearby case: one-character deletion.
            position = rng.randrange(len(value))
            value = value[:position] + value[position + 1 :]
        yield value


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


def execute() -> tuple[dict[str, Any], str]:
    catalogue = load_catalogue(CATALOGUE_PATH)
    registered = int(catalogue["sampling"]["iri_differential_per_level"])
    count = int(os.environ.get("ARROWMAPPER_RO3_IRI_CASES_PER_LEVEL", registered))
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro3")
    client = Ro1ApiClient.from_environment()
    client.login_fixture_user()
    levels = (1, 2, 3, 7)
    summaries: dict[str, Any] = {}
    disagreements: list[dict[str, Any]] = []
    server_errors = 0
    batch_serial = 0

    for level in levels:
        values = list(generated_strings(level, count, seeds[(level - 1) % len(seeds)]))
        production: dict[int, bool] = {}
        for start in range(0, len(values), 50):
            batch = values[start : start + 50]
            response = client._api_request("POST", "/api/v1/validation/validate", json=_document(batch, batch_serial))
            batch_serial += 1
            if response.status_code >= 500:
                server_errors += 1
                continue
            payload = response.json()
            invalid_ids = {
                str(item.get("row_id", ""))
                for item in payload.get("iri_syntax", {}).get("violations", [])
            }
            for offset, _ in enumerate(batch):
                production[start + offset] = f"iri-{batch_serial - 1}-{offset}" not in invalid_ids

        agree = shacl_agree = 0
        for index, value in enumerate(values):
            oracle = is_rfc3987_iri(value)
            actual = production.get(index)
            shacl = bool(SHACL_ENVELOPE.fullmatch(value))
            agree += actual == oracle
            shacl_agree += shacl == oracle
            if actual != oracle or shacl != oracle:
                disagreements.append({
                    "level": level, "index": index, "value": value,
                    "oracle_valid": oracle, "production_valid": actual, "shacl_valid": shacl,
                    "classification": "production_defect" if actual != oracle else "shacl_encoding_difference",
                    "minimal_reproducer": value,
                })
        summaries[str(level)] = {
            "generated": len(values), "production_observed": len(production),
            "production_oracle_agreement": agree / len(values) if values else 1.0,
            "shacl_oracle_agreement": shacl_agree / len(values) if values else 1.0,
            "disagreements": sum(item["level"] == level for item in disagreements),
        }

    complete = count >= registered and all(item["production_observed"] == count for item in summaries.values())
    production_defects = sum(item["classification"] == "production_defect" for item in disagreements)
    verdict = "not_supported" if production_defects or server_errors else ("supported" if complete else "pending")
    metrics = {
        "registered_cases_per_level": registered, "executed_cases_per_level": count,
        "levels": summaries, "production_defects": production_defects,
        "shacl_encoding_differences": len(disagreements) - production_defects,
        "server_errors": server_errors,
    }
    write_evidence(
        OUTPUT_ROOT / "iri_differential.json", study_id="E-RO3",
        observations={"disagreements": disagreements}, metrics=metrics,
        verdict_value=verdict, seeds=seeds,
        limitations=[
            "Levels four to six have no IRI analogue because an IRI has no type system, static semantics, or runtime behaviour.",
            "The SHACL regex checks an independent lexical envelope; the recursive recogniser is the specification oracle.",
        ],
    )
    return metrics, verdict


def main() -> int:
    metrics, verdict = execute()
    print(f"RO3 IRI differential: verdict={verdict}, production defects={metrics['production_defects']}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
