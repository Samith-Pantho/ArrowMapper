"""Shared RO5 safeguards, API client, fixture records and evidence writer.

RO5 is a black-box evaluation of the existing comparison and export code. It calls
the comparison, document, export and authentication endpoints as the five fixture
companies' standard users and reads nothing from the application's code. Nothing
in ``backend/`` or ``frontend-react/`` changes.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from validation.common.evidence import write_evidence
from validation.common.ro4 import Ro4ApiClient
from validation.common.test_database import require_test_database
from validation.seed_test_data import load_fixture_config

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro5"
CONFIG_ROOT = PACKAGE_ROOT / "config"
FIXTURE_DIRECTORY = OUTPUT_ROOT / "artifacts" / "fixtures"
EXPORT_DIRECTORY = OUTPUT_ROOT / "artifacts" / "exports"
# The record the seeding step writes. A sharded run seeds one stack per worker, each with its own account
# ids, so ARROWMAPPER_VALIDATION_FIXTURE_RECORD (the same variable seed_test_data.py writes to) points
# each worker at its own record.
FIXTURE_RECORD = Path(
    os.environ.get("ARROWMAPPER_VALIDATION_FIXTURE_RECORD") or PACKAGE_ROOT / "outputs" / "supporting" / "test_fixtures.json"
)

COMPANY_NAMES = ("Company A", "Company B", "Company C", "Company D", "Company E")
COMPANY_LETTERS = {name: name.rsplit(" ", 1)[-1] for name in COMPANY_NAMES}


def require_ro5_environment() -> None:
    require_test_database()
    if os.environ.get("ARROWMAPPER_VALIDATION_API_URL", "").rstrip("/").endswith(":8000"):
        raise RuntimeError("RO5 refuses the ordinary application port")
    verify_ro5_config_hashes()


def verify_ro5_config_hashes() -> None:
    """Refuse to run when a registered RO5 configuration file differs from its hash."""
    prereg = json.loads((CONFIG_ROOT / "preregistration.yaml").read_text(encoding="utf-8"))
    study = next(item for item in prereg["studies"] if item.get("id") == "E-RO5")
    repository_root = PACKAGE_ROOT.parent.parent
    for item in study["inputs"]:
        if "sha256" not in item or not item.get("path", "").startswith("Evaluation/validation/config/"):
            continue
        actual = hashlib.sha256((repository_root / item["path"]).read_bytes()).hexdigest()
        if actual != item.get("sha256"):
            raise RuntimeError(f"RO5 registered input hash mismatch: {item['path']}")


def load_json_config(name: str) -> dict[str, Any]:
    path = CONFIG_ROOT / name
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise ValueError(f"invalid RO5 configuration: {path}")
    return value


def registered_seeds() -> list[int]:
    data = json.loads((CONFIG_ROOT / "seeds.yaml").read_text(encoding="utf-8"))
    seeds = data.get("groups", {}).get("ro5", [])
    if len(seeds) != 10:
        raise ValueError("RO5 requires exactly ten registered seeds")
    return [int(seed) for seed in seeds]


def write_ro5(
    name: str, observations: Any, metrics: Any, verdict: str, limitations: Sequence[str] | None = None
) -> Path:
    return write_evidence(
        OUTPUT_ROOT / name, study_id="E-RO5", observations=observations, metrics=metrics,
        verdict_value=verdict, seeds=registered_seeds(), limitations=list(limitations or []),
    )


# --------------------------------------------------------------------------
# Who the fixture companies are
# --------------------------------------------------------------------------

def company_directory() -> dict[str, dict[str, str]]:
    """Resolved ids, emails and full names of the five fixture companies' standard users.

    The ids come from the password-free record the runner's seeding step writes;
    the full names come from the registered account catalogue. They are the
    ground truth the privacy search plants canaries from.
    """
    record = json.loads(FIXTURE_RECORD.read_text(encoding="utf-8"))
    config = load_fixture_config()
    directory: dict[str, dict[str, str]] = {}
    for company in config["companies"]:
        name = company["company_name"]
        user = next(item for item in company["accounts"] if item["role"] == "user")
        resolved = next(
            item for item in record["accounts"] if item["company_name"] == name and item["role"] == "user"
        )
        directory[name] = {
            "company_name": name,
            "company_id": str(resolved["company_id"]),
            "user_id": str(resolved["user_id"]),
            "email": str(user["email"]),
            "full_name": str(user.get("full_name") or ""),
        }
    return directory


# --------------------------------------------------------------------------
# API client
# --------------------------------------------------------------------------

class Ro5ApiClient(Ro4ApiClient):
    """The authenticated client RO5 uses for comparison, export and document calls."""

    def observe_save(
        self, document_id: str, content: Mapping[str, Any], *, extra: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """A save of a 234-section document goes through the gate's many GraphDB lookups, so it gets a long timeout."""
        body = {"content_json": content, **(extra or {})}
        timeout = float(os.environ.get("ARROWMAPPER_RO5_SAVE_TIMEOUT", "900"))
        return self._observe("PUT", f"/api/v1/documents/{document_id}/versions", json=body, timeout=timeout)

    def version_class_data(self, version_id: str, class_uri: str) -> dict[str, Any]:
        return self._observe(
            "GET", "/api/v1/comparison/version-class-data",
            params={"version_id": version_id, "class_uri": class_uri},
        )

    def class_versions(self, class_uri: str, company_id: str) -> dict[str, Any]:
        return self._observe(
            "GET", "/api/v1/comparison/class-versions",
            params={"class_uri": class_uri, "company_id": company_id},
        )

    def my_classes(self) -> dict[str, Any]:
        return self._observe("GET", "/api/v1/comparison/my-classes")

    def comparison_export(self, items: Sequence[Mapping[str, str]]) -> dict[str, Any]:
        """POST the comparison export; the body is the exact CSV text the server returned."""
        response = self._api_request("POST", "/api/v1/comparison/export", json={"items": list(items)})
        return {"status_code": response.status_code, "text": response.content.decode("utf-8", errors="replace"),
                "bytes": response.content}

    def export_raw(self, document_id: str, version_id: str | None = None) -> dict[str, Any]:
        """GET the JSON export; ``bytes`` is exactly what was sent, for byte comparison and search."""
        params = {"version_id": version_id} if version_id else None
        response = self._api_request("GET", f"/api/v1/documents/{document_id}/export", params=params)
        return {"status_code": response.status_code, "bytes": response.content,
                "text": response.content.decode("utf-8", errors="replace")}

    def archive_document(self, document_id: str) -> dict[str, Any]:
        return self.observe_archive(document_id)


# --------------------------------------------------------------------------
# Fixture records written by the first study and read by the rest
# --------------------------------------------------------------------------

def fixture_path(seed: int, overlap_index: int) -> Path:
    return FIXTURE_DIRECTORY / f"{seed}-o{overlap_index}.json"


def write_fixture_record(seed: int, overlap_index: int, record: Mapping[str, Any]) -> Path:
    path = fixture_path(seed, overlap_index)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8", newline="\n")
    return path


def load_fixture_records() -> list[dict[str, Any]]:
    paths = sorted(FIXTURE_DIRECTORY.glob("*-o*.json"))
    if not paths:
        raise RuntimeError("RO5 fixture records are missing; run ro5_comparison_metamorphic.py first")
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
