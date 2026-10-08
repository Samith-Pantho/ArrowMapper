#!/usr/bin/env python3
"""Validate the evidence and write the summaries, tables, figures and final manifest.

Phase 10 of the evaluation plan: after the studies, every JSON output is validated
against ``config/evidence_schema.json`` and its SHA-256 sidecar, Markdown summaries
and CSV tables are generated per objective, a few figures are drawn from the frozen
evidence, and a final manifest records the environment, the pinned inputs, the
registered configuration, every study's verdict and checksums for the output files,
so a reviewer can check an evidence set against what produced it.

Nothing here re-runs a study or edits one's evidence. Evidence that has not been
produced yet is reported as absent, not as a failure; a file that exists and does not
match its schema or its checksum is a failure and makes the exit status non-zero.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import (
    sha256_file, verify_manifest, write_csv_evidence, write_json_atomic, write_text_atomic,
)

OUTPUTS_ROOT = PACKAGE_ROOT / "outputs"
CONFIG_ROOT = PACKAGE_ROOT / "config"
SUPPORT_ROOT = OUTPUTS_ROOT / "supporting"
OBJECTIVES = ("ro1", "ro2", "ro3", "ro4", "ro5", "supporting")
# Written by this script or by foundation steps, not evidence a study produced.
NOT_EVIDENCE = {
    "claim_traceability.json", "toolchain.json", "test_fixtures.json", "final_manifest.json",
    "evidence_index.json", "case_manifest.json",
    # A materialised copy of the registered catalogue, compared with it field by field
    # when RO3 starts, rather than a study result with observations of its own.
    "fault_catalogue.json",
}
# Written by the traceability step, which lists every file's hash inside its own report.
NO_SIDECAR_EXPECTED = {"claim_traceability.csv"}
# Directories whose contents are bulky and attested by an evidence file's own hashes.
ATTESTED_DIRECTORIES = {"generated", "external_tools", "template_oracle", "steps"}
VERDICT_COLOURS = {
    "supported": "#2e7d32", "partially_supported": "#f9a825", "not_supported": "#c62828",
    "pending": "#757575", "out_of_scope": "#455a64",
}


# --------------------------------------------------------------------------
# A small JSON Schema subset, so the check needs no extra package
# --------------------------------------------------------------------------

_TYPES = {
    "string": str, "object": dict, "array": list, "boolean": bool, "null": type(None),
}


def _is_type(value: Any, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[name])


def validate(instance: Any, schema: Mapping[str, Any], path: str = "$") -> list[str]:
    """Return the errors of ``instance`` against the supported schema keywords."""
    errors: list[str] = []
    wanted = schema.get("type")
    if wanted is not None:
        names = wanted if isinstance(wanted, list) else [wanted]
        if not any(_is_type(instance, name) for name in names):
            return [f"{path}: expected {names}, found {type(instance).__name__}"]
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} is not one of {schema['enum']}")
    if "pattern" in schema and isinstance(instance, str) and not re.search(schema["pattern"], instance):
        errors.append(f"{path}: {instance!r} does not match {schema['pattern']}")
    if "minimum" in schema and isinstance(instance, (int, float)) and instance < schema["minimum"]:
        errors.append(f"{path}: {instance} is below {schema['minimum']}")
    if isinstance(instance, dict):
        for name in schema.get("required", []):
            if name not in instance:
                errors.append(f"{path}: missing required '{name}'")
        properties = schema.get("properties", {})
        for name, value in instance.items():
            if name in properties:
                errors.extend(validate(value, properties[name], f"{path}.{name}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected '{name}'")
    if isinstance(instance, list) and "items" in schema:
        for index, value in enumerate(instance):
            errors.extend(validate(value, schema["items"], f"{path}[{index}]"))
    return errors


# --------------------------------------------------------------------------
# Discovery and checks
# --------------------------------------------------------------------------

def sidecar_state(path: Path) -> str:
    """Compare a file with its recorded SHA-256.

    ``ok_after_line_ending_normalisation`` means the recorded hash matches the
    file only once Windows line endings are turned back into LF. The studies write
    LF, and ``core.autocrlf`` rewrites text files on checkout, so the sidecar still
    vouches for the content; it is accepted and counted, not hidden.
    """
    sidecar = path.with_suffix(path.suffix + ".sha256")
    if not sidecar.is_file():
        return "missing"
    recorded = sidecar.read_text(encoding="utf-8").split()[0].lower()
    if recorded == sha256_file(path):
        return "ok"
    content = path.read_bytes()
    if b"\r\n" in content and recorded == hashlib.sha256(content.replace(b"\r\n", b"\n")).hexdigest():
        return "ok_after_line_ending_normalisation"
    return "mismatch"


SIDECAR_ACCEPTED = {"ok", "ok_after_line_ending_normalisation"}


def discover_evidence(outputs_root: Path) -> list[Path]:
    """The evidence JSON files: a study_id and a verdict, directly under an objective."""
    found: list[Path] = []
    for objective in OBJECTIVES:
        directory = outputs_root / objective
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            if path.name in NOT_EVIDENCE:
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                found.append(path)
                continue
            if isinstance(payload, dict) and "study_id" in payload and "verdict" in payload:
                found.append(path)
    return found


def check_evidence(paths: Iterable[Path], schema: Mapping[str, Any], outputs_root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in paths:
        relative = path.relative_to(outputs_root).as_posix()
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            errors = validate(payload, schema)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            payload, errors = {}, [f"not valid JSON: {exc}"]
        rows.append({
            "file": relative, "study_id": payload.get("study_id", ""), "verdict": payload.get("verdict", ""),
            "created_at_utc": (payload.get("provenance") or {}).get("created_at_utc", ""),
            "limitations": len(payload.get("limitations", [])) if isinstance(payload, dict) else 0,
            "sha256": sha256_file(path), "bytes": path.stat().st_size,
            "sidecar": sidecar_state(path), "schema_errors": errors,
            "schema_valid": not errors,
        })
    return rows


def check_tables(outputs_root: Path) -> list[dict[str, Any]]:
    rows = []
    for objective in OBJECTIVES:
        directory = outputs_root / objective
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.csv")):
            if path.name in NO_SIDECAR_EXPECTED:
                continue
            with path.open(encoding="utf-8", newline="") as handle:
                header = next(csv.reader(handle), [])
            rows.append({
                "file": path.relative_to(outputs_root).as_posix(), "columns": len(header),
                "sha256": sha256_file(path), "bytes": path.stat().st_size, "sidecar": sidecar_state(path),
            })
    return rows


# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------

def bar_svg(title: str, labels: Sequence[str], values: Sequence[float], *, colours: Sequence[str] | None = None,
            maximum: float | None = None, unit: str = "") -> str:
    """A horizontal bar chart as a self-contained SVG, drawn without a plotting library."""
    width, left, row, top = 860, 300, 26, 48
    height = top + row * max(1, len(labels)) + 24
    peak = maximum if maximum is not None else (max(values) if values and max(values) > 0 else 1.0)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        'font-family="Helvetica, Arial, sans-serif" font-size="12">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="12" y="24" font-size="15" font-weight="bold">{_escape(title)}</text>',
    ]
    for index, (label, value) in enumerate(zip(labels, values)):
        y = top + index * row
        size = 0 if peak == 0 else max(0.0, min(1.0, value / peak)) * (width - left - 90)
        colour = (colours[index] if colours else "#1565c0")
        parts.append(f'<text x="{left - 8}" y="{y + 15}" text-anchor="end">{_escape(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y + 2}" width="{size:.1f}" height="{row - 8}" fill="{colour}"/>')
        parts.append(f'<text x="{left + size + 6}" y="{y + 15}">{value:g}{unit}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_figures(outputs_root: Path, claims: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    figures: dict[str, str] = {}
    figures["claim_verdicts.svg"] = bar_svg(
        "Claim verdicts (bar length: supported 3, partially 2, pending 1, not supported 0)",
        [claim["id"] for claim in claims],
        [{"supported": 3, "partially_supported": 2, "pending": 1, "not_supported": 0, "out_of_scope": 0}[claim["verdict"]]
         for claim in claims],
        colours=[VERDICT_COLOURS[claim["verdict"]] for claim in claims], maximum=3,
    )
    ro3 = outputs_root / "ro3" / "metrics.json"
    if ro3.is_file():
        per_operator = (json.loads(ro3.read_text(encoding="utf-8")).get("metrics") or {}).get("per_operator_detection") or {}
        rates = {name: item["rate"] for name, item in per_operator.items() if item.get("rate") is not None}
        if rates:
            figures["ro3_detection_by_operator.svg"] = bar_svg(
                "RO3 detection rate per fault operator (criterion 0.95)", list(rates), list(rates.values()), maximum=1.0,
            )
    invariants = outputs_root / "ro4" / "invariants.csv"
    if invariants.is_file():
        with invariants.open(encoding="utf-8", newline="") as handle:
            totals: dict[str, int] = {}
            for row in csv.DictReader(handle):
                if row["kind"] == "invariant":
                    totals[row["invariant"]] = totals.get(row["invariant"], 0) + int(row["violations"] or 0)
        if totals:
            figures["ro4_invariant_violations.svg"] = bar_svg(
                "RO4 invariant violations over all seeds (invariants 12-14 are counts, not violations)",
                list(totals), list(totals.values()),
                colours=["#c62828" if value else "#2e7d32" for value in totals.values()],
            )
    deployment = outputs_root / "supporting" / "single_command_deployment.json"
    if deployment.is_file():
        metrics = json.loads(deployment.read_text(encoding="utf-8")).get("metrics") or {}
        labels, values = [], []
        for key, label in (("seconds_to_healthy_clean", "clean run"), ("seconds_to_healthy_restart", "restart run")):
            if metrics.get(key):
                labels.append(f"{label}, median seconds to healthy")
                values.append(float(metrics[key]["median"]))
        if values:
            figures["deployment_time_to_healthy.svg"] = bar_svg(
                "Single-command deployment: time from `up -d` to every service healthy", labels, values, unit=" s",
            )
    return figures


# --------------------------------------------------------------------------
# Summaries and the manifest
# --------------------------------------------------------------------------

def summary_markdown(objective: str, rows: Sequence[Mapping[str, Any]]) -> str:
    lines = [f"# {objective.upper()} evidence summary", ""]
    if not rows:
        lines.append("No evidence file has been produced for this objective yet.")
        return "\n".join(lines) + "\n"
    lines += ["| File | Study | Verdict | Limitations | Schema | Checksum | SHA-256 |", "|---|---|---|---|---|---|---|"]
    for row in rows:
        lines.append(
            f"| `{row['file']}` | {row['study_id']} | {row['verdict']} | {row['limitations']} | "
            f"{'valid' if row['schema_valid'] else 'INVALID'} | {row['sidecar']} | `{row['sha256'][:16]}` |"
        )
    lines.append("")
    return "\n".join(lines) + "\n"


CLAIMS_FILE = "claims.yaml"
# The registered hash of claims.yaml as it stands once every claim is supported. It lives beside the
# package, not in config/, because the pipeline's own verdict write-back is what makes claims.yaml
# change during a run and so cannot be judged by its modification time.
CLAIMS_REFERENCE = PACKAGE_ROOT / "claims_criteria.sha256"
_VERDICT_VALUE = re.compile(r'("verdict":\s*")[a-z_]*(")')


def claims_reference_sha256(text: str) -> str:
    """Hash of ``claims.yaml`` with every verdict value set to ``supported``.

    The verdicts are results the pipeline writes back (pending, then supported), so this form is the same
    before, during and after a run as long as the criteria text is. After a run in which every claim is
    supported the file itself has exactly this content.
    """
    normalised = _VERDICT_VALUE.sub(r"\1supported\2", text.replace("\r\n", "\n"))
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def registered_claims_hash() -> str | None:
    if not CLAIMS_REFERENCE.is_file():
        return None
    words = CLAIMS_REFERENCE.read_text(encoding="utf-8").split()
    return words[0] if words else None


def claims_criteria_check() -> dict[str, Any]:
    """Whether the criteria text of ``claims.yaml`` is the registered one, judged by content."""
    path = CONFIG_ROOT / CLAIMS_FILE
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    registered = registered_claims_hash()
    current = claims_reference_sha256(text)
    plain = hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return {
        "sha256_with_verdicts_supported": current,
        "registered_sha256": registered,
        "criteria_match_registered": registered is not None and current == registered,
        # True once every claim has moved from pending to supported: the file then equals the reference.
        "file_equals_registered": registered is not None and plain == registered,
    }


def register_claims_criteria() -> str:
    """Write the reference hash from the present ``claims.yaml`` (a deliberate step, then committed)."""
    digest = claims_reference_sha256((CONFIG_ROOT / CLAIMS_FILE).read_text(encoding="utf-8"))
    write_text_atomic(CLAIMS_REFERENCE, f"{digest}  {CLAIMS_FILE} (verdict values set to supported)\n")
    return digest


def configuration_record() -> list[dict[str, Any]]:
    return [
        {
            "path": path.relative_to(PACKAGE_ROOT).as_posix(), "sha256": sha256_file(path),
            "modified_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
        }
        for path in sorted(CONFIG_ROOT.iterdir()) if path.is_file()
    ]


def output_files(outputs_root: Path) -> list[dict[str, Any]]:
    records = []
    for path in sorted(outputs_root.rglob("*")):
        if not path.is_file() or path.name in {".gitkeep", ".gitignore"} or path.suffix == ".sha256":
            continue
        relative = path.relative_to(outputs_root)
        if ATTESTED_DIRECTORIES & set(relative.parts) or relative.parts[0] == "supporting" and relative.name in {
            "final_manifest.json", "evidence_index.csv",
        }:
            continue
        records.append({"path": relative.as_posix(), "sha256": sha256_file(path), "bytes": path.stat().st_size})
    return records


def memory_bytes() -> int | None:
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024
    return None


def final_manifest(
    evidence: Sequence[Mapping[str, Any]], tables: Sequence[Mapping[str, Any]],
    claims: Sequence[Mapping[str, Any]], failures: Sequence[str],
) -> dict[str, Any]:
    def read(name: str) -> Any:
        path = SUPPORT_ROOT / name
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    created = sorted(row["created_at_utc"] for row in evidence if row["created_at_utc"])
    configuration = configuration_record()
    # claims.yaml is judged by content (below): the pipeline writes verdicts into it, which moves its time.
    latest_config = max((item["modified_utc"] for item in configuration if item["path"] != f"config/{CLAIMS_FILE}"), default="")
    claims_check = claims_criteria_check()
    inputs = verify_manifest(PACKAGE_ROOT / "inputs" / "manifest.sha256", REPO_ROOT)
    ruleset = None
    ro3 = OUTPUTS_ROOT / "ro3" / "metrics.json"
    if ro3.is_file():
        ruleset = (json.loads(ro3.read_text(encoding="utf-8")).get("metrics") or {}).get("graphdb_ruleset")
    deployment = OUTPUTS_ROOT / "supporting" / "single_command_deployment.json"
    images = None
    if deployment.is_file():
        images = (json.loads(deployment.read_text(encoding="utf-8")).get("metrics") or {}).get("image_ids_per_service")
    return {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": platform.python_version(), "platform": platform.platform(),
            "processor": platform.processor(), "cpu_count": os.cpu_count(), "memory_bytes": memory_bytes(),
            "toolchain": read("toolchain.json"),
            "configuration": json.loads((CONFIG_ROOT / "environment.yaml").read_text(encoding="utf-8")),
            "graphdb_ruleset": ruleset, "deployment_image_ids": images,
        },
        "pinned_inputs": inputs,
        "registered_configuration": configuration,
        "criteria_fixed_before_run": bool(created) and latest_config <= created[0] and claims_check["criteria_match_registered"],
        "claims_criteria": claims_check,
        "earliest_evidence_utc": created[0] if created else None,
        "latest_configuration_change_utc": latest_config or None,
        "seeds": json.loads((CONFIG_ROOT / "seeds.yaml").read_text(encoding="utf-8")).get("groups"),
        "studies": [
            {key: row[key] for key in ("file", "study_id", "verdict", "created_at_utc", "sha256", "sidecar", "schema_valid")}
            for row in evidence
        ],
        "claims": [{"id": claim["id"], "verdict": claim["verdict"]} for claim in claims],
        "ro3_expected_tuple_manifests": [
            {"file": path.relative_to(OUTPUTS_ROOT).as_posix(), "sha256": sha256_file(path)}
            for path in sorted((OUTPUTS_ROOT / "ro3" / "artifacts" / "manifests").glob("*.json"))
        ] if (OUTPUTS_ROOT / "ro3" / "artifacts" / "manifests").is_dir() else [],
        "ro3_shapes": (
            {"file": "ro3/artifacts/shapes.ttl", "sha256": sha256_file(OUTPUTS_ROOT / "ro3" / "artifacts" / "shapes.ttl")}
            if (OUTPUTS_ROOT / "ro3" / "artifacts" / "shapes.ttl").is_file() else None
        ),
        "archive_identifier": os.environ.get("ARROWMAPPER_ARCHIVE_ID"),
        "attested_directories": sorted(ATTESTED_DIRECTORIES),
        "failures": list(failures),
        "sidecars_accepted_after_line_ending_normalisation": [
            row["file"] for row in [*evidence, *tables] if row["sidecar"] == "ok_after_line_ending_normalisation"
        ],
        "files": output_files(OUTPUTS_ROOT),
    }


def run(outputs_root: Path = OUTPUTS_ROOT, *, write: bool = True) -> tuple[int, dict[str, Any]]:
    schema = json.loads((CONFIG_ROOT / "evidence_schema.json").read_text(encoding="utf-8"))
    evidence = check_evidence(discover_evidence(outputs_root), schema, outputs_root)
    tables = check_tables(outputs_root)
    claims = json.loads((CONFIG_ROOT / "claims.yaml").read_text(encoding="utf-8"))["claims"]
    failures = [
        f"{row['file']}: {error}" for row in evidence for error in row["schema_errors"]
    ] + [
        f"{row['file']}: checksum sidecar {row['sidecar']}"
        for row in [*evidence, *tables] if row["sidecar"] not in SIDECAR_ACCEPTED
    ]
    manifest = final_manifest(evidence, tables, claims, failures)
    if write:
        SUPPORT_ROOT.mkdir(parents=True, exist_ok=True)
        (SUPPORT_ROOT / "summaries").mkdir(exist_ok=True)
        (SUPPORT_ROOT / "figures").mkdir(exist_ok=True)
        for objective in OBJECTIVES:
            rows = [row for row in evidence if row["file"].split("/")[0] == objective]
            write_text_atomic(SUPPORT_ROOT / "summaries" / f"{objective}.md", summary_markdown(objective, rows))
        for name, svg in build_figures(outputs_root, claims).items():
            write_text_atomic(SUPPORT_ROOT / "figures" / name, svg)
        index_rows = [
            {"kind": "evidence", "file": row["file"], "study_id": row["study_id"], "verdict": row["verdict"],
             "sha256": row["sha256"], "bytes": row["bytes"], "sidecar": row["sidecar"],
             "schema_valid": row["schema_valid"]}
            for row in evidence
        ] + [
            {"kind": "table", "file": row["file"], "study_id": "", "verdict": "", "sha256": row["sha256"],
             "bytes": row["bytes"], "sidecar": row["sidecar"], "schema_valid": ""}
            for row in tables
        ]
        write_csv_evidence(
            SUPPORT_ROOT / "evidence_index.csv",
            ("kind", "file", "study_id", "verdict", "sha256", "bytes", "sidecar", "schema_valid"), index_rows,
        )
        destination = write_json_atomic(SUPPORT_ROOT / "final_manifest.json", manifest)
        write_text_atomic(
            destination.with_suffix(destination.suffix + ".sha256"),
            f"{sha256_file(destination)}  {destination.name}\n",
        )
    return (1 if failures else 0), manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--register-claims-criteria", action="store_true",
        help="record the reference hash of config/claims.yaml (verdict values set to 'supported'); commit the file",
    )
    if parser.parse_args().register_claims_criteria:
        print(f"Registered claims criteria hash {register_claims_criteria()} in {CLAIMS_REFERENCE.name}.")
        return 0
    status, manifest = run()
    verdicts: dict[str, int] = {}
    for study in manifest["studies"]:
        verdicts[study["verdict"]] = verdicts.get(study["verdict"], 0) + 1
    print(
        f"Final manifest: {len(manifest['studies'])} evidence files ({verdicts}), "
        f"{len(manifest['failures'])} failure(s); criteria fixed before run: {manifest['criteria_fixed_before_run']}."
    )
    for failure in manifest["failures"][:20]:
        print(f"  FAILURE {failure}", file=sys.stderr)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
