"""Evidence provenance, checksums, manifests, and atomic JSON output."""

from __future__ import annotations

import hashlib
import csv
import json
import os
import platform
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def sha256_file(path: Path | str) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_sha256_manifest(path: Path | str) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for line_number, raw_line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            digest, relative_path = line.split(maxsplit=1)
        except ValueError as exc:
            raise ValueError(f"invalid manifest line {line_number}: {raw_line!r}") from exc
        relative_path = relative_path.lstrip("* ")
        if len(digest) != 64 or any(char not in "0123456789abcdefABCDEF" for char in digest):
            raise ValueError(f"invalid SHA-256 on manifest line {line_number}")
        entries.append((digest.lower(), relative_path))
    return entries


def verify_manifest(manifest_path: Path | str, repo_root: Path | str) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    root = Path(repo_root).resolve()
    for expected, relative_path in parse_sha256_manifest(manifest_path):
        candidate = (root / relative_path).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"manifest path escapes repository: {relative_path}") from exc
        exists = candidate.is_file()
        actual = sha256_file(candidate) if exists else None
        checks.append(
            {
                "path": relative_path,
                "exists": exists,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "matches": exists and actual == expected,
            }
        )
    return {"valid": bool(checks) and all(item["matches"] for item in checks), "files": checks}


def verify_registered_inputs(
    preregistration_path: Path | str, repo_root: Path | str, study_ids: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Check every input of the chosen studies that carries a ``sha256`` in ``preregistration.yaml``.

    Paths are relative to the repository root. A file that is missing or whose hash differs is a
    mismatch; an input with no hash is not checked, and is listed so the gap is visible.
    """
    registration = json.loads(Path(preregistration_path).read_text(encoding="utf-8"))
    wanted = set(study_ids) if study_ids is not None else None
    root = Path(repo_root).resolve()
    checks: list[dict[str, Any]] = []
    unhashed: list[dict[str, str]] = []
    seen: set[str] = set()
    for study in registration.get("studies", []):
        if wanted is not None and study.get("id") not in wanted:
            continue
        seen.add(study.get("id"))
        for item in study.get("inputs", []):
            relative = str(item.get("path", ""))
            if "sha256" not in item:
                unhashed.append({"study": study["id"], "path": relative})
                continue
            candidate = (root / relative).resolve()
            try:
                candidate.relative_to(root)
            except ValueError as exc:
                raise ValueError(f"registered input escapes repository: {relative}") from exc
            exists = candidate.is_file()
            actual = sha256_file(candidate) if exists else None
            checks.append({
                "study": study["id"], "path": relative, "exists": exists,
                "expected_sha256": str(item["sha256"]).lower(), "actual_sha256": actual,
                "matches": exists and actual == str(item["sha256"]).lower(),
            })
    unknown = sorted((wanted or set()) - seen)
    return {"valid": all(item["matches"] for item in checks) and not unknown,
            "unknown_studies": unknown, "inputs": checks, "unhashed": unhashed}


def runtime_metadata(seeds: Iterable[int] = ()) -> dict[str, Any]:
    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "seeds": list(seeds),
    }


def evidence_write_retries(retries: int | None = None) -> int:
    """Return the requested number of retries for transient evidence-write failures."""
    value = retries if retries is not None else int(
        os.environ.get("ARROWMAPPER_EVIDENCE_WRITE_RETRIES", "5")
    )
    if value < 0:
        raise ValueError("evidence write retries must be zero or greater")
    return value


def replace_with_retry(
    temporary_path: Path, destination: Path, *, retries: int | None = None
) -> None:
    """Atomically replace ``destination``, retrying transient Windows file locks."""
    retry_count = evidence_write_retries(retries)
    for attempt in range(retry_count + 1):
        try:
            os.replace(temporary_path, destination)
            return
        except OSError:
            if attempt == retry_count:
                raise
            time.sleep(min(0.05 * (2 ** attempt), 1.0))


def write_json_atomic(
    path: Path | str, payload: Any, *, retries: int | None = None
) -> Path:
    content = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return write_text_atomic(path, content, retries=retries)


def write_text_atomic(
    path: Path | str, content: str, *, retries: int | None = None
) -> Path:
    """Write UTF-8 text through a same-directory temporary file.

    Besides avoiding partial reports, this is more reliable than truncating an
    existing file directly on Windows-mounted WSL workspaces.
    """
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.parent / f".{destination.name}.{uuid.uuid4().hex}.tmp"
    try:
        with temporary_path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(temporary_path, destination, retries=retries)
    except BaseException:
        try:
            temporary_path.unlink()
        except FileNotFoundError:
            pass
        raise
    return destination


def write_csv_evidence(
    path: Path | str, fieldnames: Iterable[str], rows: Iterable[dict[str, Any]], *,
    retries: int | None = None,
) -> Path:
    """Atomically write CSV evidence and its SHA-256 sidecar."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.parent / f".{destination.name}.{uuid.uuid4().hex}.tmp"
    try:
        with temporary_path.open("x", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(fieldnames), extrasaction="raise")
            writer.writeheader()
            writer.writerows(rows)
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(temporary_path, destination, retries=retries)
    except BaseException:
        try:
            temporary_path.unlink()
        except FileNotFoundError:
            pass
        raise
    checksum_path = destination.with_suffix(destination.suffix + ".sha256")
    write_text_atomic(
        checksum_path, f"{sha256_file(destination)}  {destination.name}\n", retries=retries
    )
    return destination


def write_evidence(
    path: Path | str,
    *,
    study_id: str,
    observations: Any,
    metrics: Any,
    verdict_value: str,
    seeds: Iterable[int] = (),
    limitations: Iterable[str] = (),
    write_retries: int | None = None,
) -> Path:
    allowed = {"supported", "partially_supported", "not_supported", "out_of_scope", "pending"}
    if verdict_value not in allowed:
        raise ValueError(f"unsupported verdict: {verdict_value}")
    payload = {
        "schema_version": 1,
        "study_id": study_id,
        "observations": observations,
        "metrics": metrics,
        "verdict": verdict_value,
        "limitations": list(limitations),
        "provenance": runtime_metadata(seeds),
    }
    destination = write_json_atomic(path, payload, retries=write_retries)
    checksum_path = destination.with_suffix(destination.suffix + ".sha256")
    write_text_atomic(
        checksum_path,
        f"{sha256_file(destination)}  {destination.name}\n",
        retries=write_retries,
    )
    return destination
