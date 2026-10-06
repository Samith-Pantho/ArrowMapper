#!/usr/bin/env python3
"""Evaluate unit retrieval and its registered no-reasoning ablation."""

from __future__ import annotations

import argparse
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.run_log import event, track
from validation.common.evidence import write_evidence
from validation.common.ro1 import build_registered_cases, load_population, registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro2 import (
    UnitValue,
    api_units,
    direct_pca_units,
    entailed_units,
    explicit_seealso_units,
    unit_comparison,
)


OUTPUT = PACKAGE_ROOT / "outputs" / "ro2" / "unit_entailment.json"
STUDY_ID = "E-RO2"
ABLATION_REPOSITORY = "pca_rdl_no_reasoning_validation_test"
CORE_GRAPH = "http://rds.posccaesar.org/ontology/plm/ont/core"
SEED_FILES = ("PLM Core.ttl", "PLM Equipment.ttl", "PLM Process.ttl", "PLM Uom.ttl")


def _ensure_ablation_repository(client: Ro1ApiClient) -> str:
    """Create and seed an isolated GraphDB repository with the empty ruleset."""
    repository = os.environ.get(
        "ARROWMAPPER_VALIDATION_NO_REASONING_REPOSITORY", ABLATION_REPOSITORY
    )
    if not repository.lower().endswith("_test"):
        raise RuntimeError("no-reasoning repository name must end in '_test'")
    endpoint = f"{client.graphdb_url}/rest/repositories/{repository}"
    response = client.session.get(endpoint, timeout=client.timeout)
    if response.status_code == 404:
        template = (
            REPO_ROOT
            / "backend/app/infrastructure/resources/pca_rdl_repository_config.ttl"
        ).read_text(encoding="utf-8")
        config = template.replace('"pca_rdl"', f'"{repository}"').replace(
            'graphdb:ruleset "owl2-rl"', 'graphdb:ruleset "empty"'
        )
        created = client.session.post(
            f"{client.graphdb_url}/rest/repositories",
            files={"config": ("repository-config.ttl", config.encode("utf-8"), "text/turtle")},
            timeout=client.timeout,
        )
        if created.status_code not in (200, 201):
            raise RuntimeError(
                f"could not create no-reasoning repository: HTTP {created.status_code} "
                f"{created.text[:500]}"
            )
        for filename in SEED_FILES:
            source = REPO_ROOT / "IDO-PCA RDL" / filename
            with source.open("rb") as handle:
                loaded = client.session.post(
                    f"{client.graphdb_url}/repositories/{repository}/statements",
                    params={"context": f"<{CORE_GRAPH}>"},
                    data=handle,
                    headers={"Content-Type": "text/turtle"},
                    timeout=max(client.timeout, 180.0),
                )
            if loaded.status_code not in (200, 204):
                raise RuntimeError(
                    f"could not seed {filename}: HTTP {loaded.status_code} {loaded.text[:500]}"
                )
    elif response.status_code != 200:
        raise RuntimeError(
            f"could not inspect no-reasoning repository: HTTP {response.status_code}"
        )
    return repository


def _ablation_units(client: Ro1ApiClient, repository: str) -> dict[str, set[UnitValue]]:
    query = """
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX om2: <http://www.ontology-of-units-of-measure.org/resource/om-2/>
    SELECT DISTINCT ?quality ?uom ?uomLabel ?uomSymbol WHERE {
      ?quality rdfs:seeAlso ?uom .
      ?uom rdfs:label ?uomLabel .
      OPTIONAL { ?uom om2:symbol ?uomSymbol }
    }
    """
    response = client.session.post(
        f"{client.graphdb_url}/repositories/{repository}",
        data={"query": query},
        headers={"Accept": "application/sparql-results+json"},
        timeout=max(client.timeout, 180.0),
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"no-reasoning query failed: HTTP {response.status_code} {response.text[:500]}"
        )
    values: dict[str, set[UnitValue]] = defaultdict(set)
    for binding in response.json().get("results", {}).get("bindings", []):
        values[binding["quality"]["value"]].add(
            UnitValue(
                uri=binding["uom"]["value"],
                label=binding["uomLabel"]["value"],
                symbol=binding.get("uomSymbol", {}).get("value", ""),
            )
        )
    return values


def execute(*, class_limit: int | None = None) -> tuple[dict[str, Any], str]:
    population, oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro2")
    classes = (
        population.equipment_classes[:class_limit]
        if class_limit is not None
        else population.equipment_classes
    )
    if not classes:
        raise ValueError("RO2 unit evaluation requires at least one equipment class")
    client = Ro1ApiClient.from_environment()
    client.login_fixture_admin()

    registered_cases = build_registered_cases(population, seeds)
    selected_class_uris = {term.uri for term in classes}
    reachable = {
        term.uri
        for case in registered_cases
        if case.class_uri in selected_class_uris
        for term in case.qualities
    }
    api_by_quality: dict[str, set[UnitValue]] = defaultdict(set)
    response = client.all_qualities()
    for item in response.get("qualities", []):
        quality_uri = item.get("quality")
        if quality_uri:
            api_by_quality[str(quality_uri)].update(api_units((item,)))

    ablation_status = "complete"
    ablation_reason = None
    try:
        ablation_repository = _ensure_ablation_repository(client)
        ablation_by_quality = _ablation_units(client, ablation_repository)
    except Exception as exc:
        ablation_status = "incomplete"
        ablation_reason = str(exc)
        ablation_repository = None
        ablation_by_quality = {}

    observations = []
    api_failures = 0
    ablation_unexpected = 0
    qualities_with_units = 0
    entailed_relation_count = 0
    direct_relation_count = 0
    explicit_seealso_count = 0
    api_relation_count = 0
    label_matches = label_total = symbol_matches = symbol_total = 0
    tp = fp = fn = 0
    for quality_uri in track(sorted(reachable), "unit entailment qualities"):
        direct = direct_pca_units(oracle, quality_uri)
        explicit = explicit_seealso_units(oracle, quality_uri)
        entailed = entailed_units(oracle, quality_uri)
        api = api_by_quality.get(quality_uri, set())
        comparison = unit_comparison(entailed, api)
        ablation = ablation_by_quality.get(quality_uri, set())
        ablation_expected = explicit
        ablation_pass = ablation == ablation_expected
        api_failures += int(not comparison["pass"])
        ablation_unexpected += int(ablation_status == "complete" and not ablation_pass)
        qualities_with_units += int(bool(entailed))
        direct_relation_count += len(direct)
        explicit_seealso_count += len(explicit)
        entailed_relation_count += len(entailed)
        api_relation_count += len(api)
        tp += comparison["true_positive"]
        fp += comparison["false_positive"]
        fn += comparison["false_negative"]
        label_matches += comparison["label_matches"]
        label_total += comparison["label_total"]
        symbol_matches += comparison["symbol_matches"]
        symbol_total += comparison["symbol_total"]
        observations.append(
            {
                "quality_uri": quality_uri,
                "direct_pca_units": [item.as_dict() for item in sorted(direct)],
                "explicit_rdfs_see_also_units": [item.as_dict() for item in sorted(explicit)],
                "entailed_units": [item.as_dict() for item in sorted(entailed)],
                "api_units": [item.as_dict() for item in sorted(api)],
                "api_comparison": comparison,
                "no_reasoning_units": [item.as_dict() for item in sorted(ablation)],
                "no_reasoning_expected": [item.as_dict() for item in sorted(ablation_expected)],
                "no_reasoning_pass": ablation_pass if ablation_status == "complete" else None,
            }
        )

    actual_denominator = tp + fp
    expected_denominator = tp + fn
    complete = len(classes) == len(population.equipment_classes)
    ablation_delta = entailed_relation_count - sum(
        len(values) for quality, values in ablation_by_quality.items() if quality in reachable
    )
    metrics = {
        "registered_classes": len(population.equipment_classes),
        "evaluated_classes": len(classes),
        "reachable_quality_count": len(reachable),
        "qualities_with_default_or_applicable_unit": qualities_with_units,
        "direct_pca_relation_count": direct_relation_count,
        "explicit_rdfs_see_also_relation_count": explicit_seealso_count,
        "entailed_relation_count": entailed_relation_count,
        "api_relation_count": api_relation_count,
        "unit_precision": tp / actual_denominator if actual_denominator else 1.0,
        "unit_recall": tp / expected_denominator if expected_denominator else 1.0,
        "unit_label_accuracy": label_matches / label_total if label_total else 1.0,
        "unit_symbol_accuracy": symbol_matches / symbol_total if symbol_total else 1.0,
        "api_failing_qualities": api_failures,
        "ablation": {
            "status": ablation_status,
            "repository": ablation_repository,
            "reason": ablation_reason,
            "unexpected_quality_count": ablation_unexpected,
            "disappearing_relation_count": ablation_delta,
            "expected_failure_observed": ablation_status == "complete" and ablation_delta > 0,
        },
        "complete": complete,
    }
    if api_failures:
        verdict = "not_supported"
    elif not complete:
        verdict = "pending"
    elif ablation_status != "complete" or ablation_unexpected or ablation_delta <= 0:
        verdict = "partially_supported"
    else:
        verdict = "supported"
    write_evidence(
        OUTPUT,
        study_id=STUDY_ID,
        observations=observations,
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=(
            "The result depends on the registered GraphDB OWL 2 RL ruleset.",
            "Only units reachable from qualities licensed to the registered equipment population are included.",
        ),
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--class-limit", type=int)
    args = parser.parse_args()
    metrics, verdict = execute(class_limit=args.class_limit)
    print(
        f"RO2 units: {metrics['reachable_quality_count']} qualities, "
        f"{metrics['api_failing_qualities']} API failures, verdict={verdict}"
    )
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro2_unit_entailment", main))
