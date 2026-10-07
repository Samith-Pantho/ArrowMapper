"""Shared RO4 safeguards, API client and container control.

RO4 drives the public document API as the registered Company A standard user, a
second tenant's standard user for isolation probes, and an administrator only for
the audit cross-check (the document routes refuse administrators outright). It
reads PostgreSQL directly and read-only through ``ro4_db``. Nothing in
``backend/`` or ``frontend-react/`` changes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping

from validation.common.evidence import write_evidence
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro4_log import event
from validation.common.test_database import require_test_database
from validation.seed_test_data import load_fixture_config

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro4"
CONFIG_ROOT = PACKAGE_ROOT / "config"
COMPOSE_OVERRIDE = PACKAGE_ROOT.parent / "docker-compose.validation.ro4-workers.yml"

# A study that runs beside others on a stack of its own carries _s<n> after the objective suffix.
GRAPHDB_CONTAINER_PATTERN = re.compile(r"arrow_mapper_validation_test_graphdb(?:_ro[1-5](?:_s[0-9]+)?)?")
BACKEND_CONTAINER_PATTERN = re.compile(r"arrow_mapper_validation_test_backend(?:_ro[1-5](?:_s[0-9]+)?)?")

# One seam for every docker call, so the container control can be tested.
CommandRunner = Callable[..., "subprocess.CompletedProcess[str]"]


def run_command(command: list[str], *, timeout: float = 120.0) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)


def require_ro4_environment() -> None:
    require_test_database()
    if os.environ.get("ARROWMAPPER_VALIDATION_API_URL", "").rstrip("/").endswith(":8000"):
        raise RuntimeError("RO4 refuses the ordinary application port")
    verify_ro4_config_hashes()


def verify_ro4_config_hashes() -> None:
    """Refuse to run when a registered RO4 configuration file differs from its hash."""
    prereg = json.loads((CONFIG_ROOT / "preregistration.yaml").read_text(encoding="utf-8"))
    study = next(item for item in prereg["studies"] if item.get("id") == "E-RO4")
    repository_root = PACKAGE_ROOT.parent.parent
    for item in study["inputs"]:
        if "sha256" not in item or not item.get("path", "").startswith("Evaluation/validation/config/"):
            continue
        path = repository_root / item["path"]
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != item.get("sha256"):
            raise RuntimeError(f"RO4 registered input hash mismatch: {item['path']}")


def load_json_config(name: str) -> dict[str, Any]:
    path = CONFIG_ROOT / name
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise ValueError(f"invalid RO4 configuration: {path}")
    return value


def registered_seeds() -> list[int]:
    data = json.loads((CONFIG_ROOT / "seeds.yaml").read_text(encoding="utf-8"))
    seeds = data.get("groups", {}).get("ro4", [])
    if len(seeds) != 10:
        raise ValueError("RO4 requires exactly ten registered seeds")
    return [int(seed) for seed in seeds]


def write_ro4(
    name: str, observations: Any, metrics: Any, verdict: str, limitations: list[str] | None = None
) -> Path:
    return write_evidence(
        OUTPUT_ROOT / name, study_id="E-RO4", observations=observations, metrics=metrics,
        verdict_value=verdict, seeds=registered_seeds(), limitations=limitations or [],
    )


# --------------------------------------------------------------------------
# Containers
# --------------------------------------------------------------------------

def _container(prefix: str, pattern: "re.Pattern[str]") -> str:
    suffix = os.environ.get("ARROWMAPPER_VALIDATION_NAME_SUFFIX", "")
    name = f"{prefix}{suffix}"
    if not pattern.fullmatch(name):
        raise RuntimeError(f"refusing unsafe container target: {name}")
    return name


def graphdb_container() -> str:
    return _container("arrow_mapper_validation_test_graphdb", GRAPHDB_CONTAINER_PATTERN)


def backend_container() -> str:
    return _container("arrow_mapper_validation_test_backend", BACKEND_CONTAINER_PATTERN)


def wait_healthy(
    container: str, *, timeout: float = 240.0, runner: CommandRunner = run_command,
    sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
) -> bool:
    """Wait until the named container reports healthy; False if it never does."""
    deadline = clock() + timeout
    started = clock()
    next_note = started + 20.0
    event("waiting for container health", container=container, timeout_s=int(timeout))
    while clock() < deadline:
        health = runner(["docker", "inspect", "--format", "{{.State.Health.Status}}", container], timeout=15)
        if health.returncode == 0 and health.stdout.strip() == "healthy":
            event("container healthy", container=container, after_s=int(clock() - started))
            return True
        if clock() >= next_note:
            event("still waiting for container health", container=container,
                  status=health.stdout.strip() or f"exit {health.returncode}", waited_s=int(clock() - started))
            next_note = clock() + 20.0
        sleep(2.0)
    event("container never became healthy", container=container, waited_s=int(clock() - started))
    return False


@contextmanager
def graphdb_unavailable(*, runner: CommandRunner = run_command) -> Iterator[str]:
    """Stop only the named validation GraphDB container, and confirm it healthy on exit."""
    container = graphdb_container()
    event("stopping the store", container=container)
    stop = runner(["docker", "stop", container], timeout=90)
    if stop.returncode != 0:
        raise RuntimeError(f"could not stop {container}: {stop.stderr.strip()}")
    try:
        yield container
    finally:
        event("starting the store again", container=container)
        started = runner(["docker", "start", container], timeout=90)
        if started.returncode != 0:
            raise RuntimeError(f"could not restart {container}: {started.stderr.strip()}")
        if not wait_healthy(container, runner=runner):
            raise RuntimeError(f"{container} did not become healthy after restart")


def await_store_ready(
    api: Any, content: Mapping[str, Any], *, timeout: float = 180.0,
    sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
) -> bool:
    """Wait until a restarted store answers a clean document with ``pass`` again.

    A healthy container is not a ready repository: the health check only tests the
    port, so the first requests after a restart can still report the store
    unavailable. The save that follows an outage must not be judged until it is up.
    """
    deadline = clock() + timeout
    started = clock()
    next_note = started + 30.0
    while clock() < deadline:
        observed = api.validation_status(content)
        if observed == "pass":
            event("store ready", after_s=int(clock() - started))
            return True
        if clock() >= next_note:
            event("store not ready yet", reported=observed, waited_s=int(clock() - started))
            next_note = clock() + 30.0
        sleep(3.0)
    event("store never became ready", waited_s=int(clock() - started))
    return False


def kill_backend(*, runner: CommandRunner = run_command) -> bool:
    container = backend_container()
    killed = runner(["docker", "kill", container], timeout=60).returncode == 0
    event("backend killed" if killed else "backend kill failed", container=container)
    return killed


def restart_backend(*, runner: CommandRunner = run_command) -> bool:
    container = backend_container()
    event("starting the backend again", container=container)
    started = runner(["docker", "start", container], timeout=90)
    return started.returncode == 0 and wait_healthy(container, runner=runner)


def backend_worker_configuration(*, runner: CommandRunner = run_command) -> dict[str, Any]:
    """Record how many uvicorn workers the backend runs, and the override that set it."""
    declared = int(os.environ.get("ARROWMAPPER_RO4_BACKEND_WORKERS", "1"))
    listing = runner(["docker", "top", backend_container()], timeout=30)
    return {
        "declared_workers": declared,
        "compose_override": COMPOSE_OVERRIDE.name if declared > 1 else None,
        "compose_override_sha256": (
            hashlib.sha256(COMPOSE_OVERRIDE.read_bytes()).hexdigest()
            if declared > 1 and COMPOSE_OVERRIDE.is_file() else None
        ),
        "process_listing": listing.stdout.strip().splitlines()[:40] if listing.returncode == 0 else [],
    }


# --------------------------------------------------------------------------
# API client
# --------------------------------------------------------------------------

class Ro4ApiClient(Ro1ApiClient):
    """The authenticated client every live RO4 study uses."""

    def login_fixture_company(self, company_name: str, role: str) -> dict[str, str]:
        """Sign in as one fixture company's account and keep that account on renewal.

        The base client renews a session as Company A. A second tenant's session
        must stay that tenant's, or an isolation probe would silently become an
        ordinary same-tenant request after the first token renewal.
        """
        config = load_fixture_config()
        company = next(item for item in config["companies"] if item["company_name"] == company_name)
        self._fixture_account = next(item for item in company["accounts"] if item["role"] == role)
        self._fixture_role = role
        self._login_fixture(role)
        return {"email": self._fixture_account["email"], "role": role, "company": company_name}

    # ----- documents -------------------------------------------------------

    def create_document(self, name: str) -> dict[str, Any]:
        return self.json_request("POST", "/api/v1/documents", payload={"document_name": name})

    def observe_save(
        self, document_id: str, content: Mapping[str, Any], *, extra: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        body = {"content_json": content, **(extra or {})}
        return self._observe("PUT", f"/api/v1/documents/{document_id}/versions", json=body)

    def observe_versions(self, document_id: str) -> dict[str, Any]:
        return self._observe("GET", f"/api/v1/documents/{document_id}/versions")

    def observe_version(self, document_id: str, version_id: str) -> dict[str, Any]:
        return self._observe("GET", f"/api/v1/documents/{document_id}/versions/{version_id}")

    def observe_latest(self, document_id: str) -> dict[str, Any]:
        return self._observe("GET", f"/api/v1/documents/{document_id}/versions/latest")

    def observe_export(self, document_id: str) -> dict[str, Any]:
        return self._observe("GET", f"/api/v1/documents/{document_id}/export")

    def observe_document(self, document_id: str) -> dict[str, Any]:
        return self._observe("GET", f"/api/v1/documents/{document_id}")

    def observe_archive(self, document_id: str) -> dict[str, Any]:
        return self._observe("DELETE", f"/api/v1/documents/{document_id}")

    def observe_audit(self, document_id: str) -> dict[str, Any]:
        return self._observe(
            "GET", "/api/v1/audit", params={"entity_id": document_id, "skip": 0, "limit": 10000}
        )

    def validation_status(self, content: Mapping[str, Any]) -> str:
        """The overall status the validation route reports; the route writes nothing."""
        result = self._observe("POST", "/api/v1/validation/validate", json={"sections": content.get("sections", [])})
        body = result.get("body")
        if result["status_code"] != 200 or not isinstance(body, dict):
            return f"http_{result['status_code']}"
        return str(body.get("overall_status", "unavailable"))

    def _observe(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        response = self._api_request(method, path, **kwargs)
        try:
            body: Any = response.json() if response.content else None
        except ValueError:
            body = response.text
        return {"status_code": response.status_code, "body": body}


def truncate_body(body: Any, limit: int) -> Any:
    text = json.dumps(body, ensure_ascii=False, default=str)
    return body if len(text) <= limit else {"truncated": text[:limit]}
