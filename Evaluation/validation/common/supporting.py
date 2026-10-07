"""Shared infrastructure for the two supporting studies.

The supporting objective carries the two properties the thesis asserts outside
the research question: tenant isolation (``C-TENANT-ISOLATION``) and
single-command deployment (``C-SINGLE-COMMAND``). Neither answers an RQ clause,
and both pass through the same evidence, verdict and traceability machinery as
RO1 to RO5.

Each supporting study owns its own stack, the way each objective does when it is
selected on its own: its own Compose project, its own container, volume and
network names, and its own host ports. Nothing is shared between the two studies
or with any RO stack, so a supporting study can run beside any other objective
and can never reach the ordinary application. A study brings its stack up from
the single ``docker compose up -d`` the deployment claim is about, waits for the
ontology provisioning line in the backend's own log (the health endpoint answers
"ok" without ever asking GraphDB), seeds the five fixture companies through the
application API, and tears the stack down again when it ends.

Nothing here imports from ``backend/`` or ``frontend-react/``; both studies are
black-box evaluations of the deployed artefacts.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import platform
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Sequence

from validation.common.evidence import write_evidence
from validation.common.ro4 import Ro4ApiClient
from validation.common.supporting_log import Every, current, event
from validation.common.test_database import assert_connected_test_database, require_test_database
from validation.seed_test_data import ApiClient, load_fixture_config, seed_validation_fixtures

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "supporting"
CONFIG_ROOT = PACKAGE_ROOT / "config"
COMPOSE_FILE = EVALUATION_ROOT / "docker-compose.validation.yml"

STUDY_ID = "E-SUPPORTING"

# The backend's own provisioning markers. "Healthy" is not "provisioned": the
# health endpoint answers without checking GraphDB, so the log line is the signal.
LOADED = "PCA RDL ontology loaded"
ALREADY = "PCA RDL ontology already loaded"
FAILED = ("GraphDB auto-provisioning failed", "Skipping GraphDB auto-provisioning")
STARTED = "ArrowMapper API started successfully."

UP_TIMEOUT_SECONDS = 600
PROVISION_TIMEOUT_SECONDS = 240

Runner = Callable[..., "subprocess.CompletedProcess[str]"]


# --------------------------------------------------------------------------
# One stack per study
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Stack:
    """One supporting study's isolated stack.

    ``suffix`` namespaces the container, volume and network names; ``project``
    namespaces the Compose project. The ports are outside every range the RO
    runs use (base 8100/7300/55432/5100 plus ten per objective, so up to offset
    50), so a supporting study never competes with an objective for a port.
    """

    key: str
    project: str
    suffix: str
    postgres_port: int
    graphdb_port: int
    backend_port: int
    frontend_port: int

    @property
    def api_url(self) -> str:
        return f"http://localhost:{self.backend_port}"

    @property
    def graphdb_url(self) -> str:
        return f"http://localhost:{self.graphdb_port}"

    @property
    def services(self) -> dict[str, str]:
        return {
            "PostgreSQL": f"arrow_mapper_validation_test_db{self.suffix}",
            "GraphDB": f"arrow_mapper_validation_test_graphdb{self.suffix}",
            "FastAPI backend": f"arrow_mapper_validation_test_backend{self.suffix}",
            "React frontend": f"arrow_mapper_validation_test_frontend{self.suffix}",
        }

    @property
    def backend_container(self) -> str:
        return self.services["FastAPI backend"]

    @property
    def ports(self) -> dict[str, str]:
        return {
            "ARROWMAPPER_VALIDATION_POSTGRES_PORT": str(self.postgres_port),
            "ARROWMAPPER_VALIDATION_GRAPHDB_PORT": str(self.graphdb_port),
            "ARROWMAPPER_VALIDATION_BACKEND_PORT": str(self.backend_port),
            "ARROWMAPPER_VALIDATION_FRONTEND_PORT": str(self.frontend_port),
        }


ISOLATION_STACK = Stack(
    key="isolation", project="arrowmapper-validation-isolation", suffix="_isolation",
    postgres_port=55492, graphdb_port=7360, backend_port=8160, frontend_port=5160,
)
DEPLOYMENT_STACK = Stack(
    key="deploy", project="arrowmapper-validation-deploy", suffix="_deploy",
    postgres_port=55502, graphdb_port=7370, backend_port=8170, frontend_port=5170,
)
STACKS = {stack.key: stack for stack in (ISOLATION_STACK, DEPLOYMENT_STACK)}


def reuse_existing_stack() -> bool:
    """Whether the study must leave stack lifecycle and targets alone.

    Set ``ARROWMAPPER_SUPPORTING_REUSE_STACK=1`` to run a study against a stack
    that is already up, which is for debugging: the run is then not a
    single-command deployment of its own and says so in its limitations.
    """
    return os.environ.get("ARROWMAPPER_SUPPORTING_REUSE_STACK") == "1"


def database_url(stack: Stack) -> str:
    user = os.environ.get("ARROWMAPPER_VALIDATION_POSTGRES_USER", "arrow_mapper_test")
    password = os.environ.get("ARROWMAPPER_VALIDATION_POSTGRES_PASSWORD", "arrow_mapper_test_pass")
    name = os.environ.get("ARROWMAPPER_VALIDATION_POSTGRES_DB", "arrow_mapper_validation_test")
    return f"postgresql://{user}:{password}@localhost:{stack.postgres_port}/{name}"


def stack_overrides(stack: Stack) -> dict[str, str]:
    """The environment that points every client and container name at ``stack``."""
    return {
        "ARROWMAPPER_VALIDATION_MODE": "1",
        "ARROWMAPPER_VALIDATION_NAME_SUFFIX": stack.suffix,
        **stack.ports,
        "ARROWMAPPER_VALIDATION_DATABASE_URL": database_url(stack),
        "ARROWMAPPER_VALIDATION_API_URL": stack.api_url,
        "ARROWMAPPER_VALIDATION_GRAPHDB_URL": stack.graphdb_url,
        "ARROWMAPPER_VALIDATION_FRONTEND_URL": f"http://localhost:{stack.frontend_port}",
        "ARROWMAPPER_VALIDATION_BACKEND_CONTAINER": stack.backend_container,
        "ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY": os.environ.get(
            "ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY", "pca_rdl_validation_test"
        ),
    }


def apply_stack_environment(stack: Stack, *, allow_reuse: bool = False) -> dict[str, str]:
    """Point this process at ``stack`` and return what was set.

    The runner exports the shared stack's ports; a supporting study owns a stack
    of its own, so it overrides them for itself rather than inheriting a target
    that belongs to another objective. A study that may be pointed at a stack
    somebody else started passes ``allow_reuse``, and then
    ``ARROWMAPPER_SUPPORTING_REUSE_STACK=1`` leaves the inherited environment
    untouched. The deployment study never allows that: a stack it did not bring
    up itself is not a single-command deployment.
    """
    if allow_reuse and reuse_existing_stack():
        return {}
    overrides = stack_overrides(stack)
    os.environ.update(overrides)
    return overrides


def environment(stack: Stack) -> dict[str, str]:
    """The full environment a ``docker compose`` call for ``stack`` runs with."""
    return {**os.environ, **stack_overrides(stack)}


# --------------------------------------------------------------------------
# Compose and container control
# --------------------------------------------------------------------------

def run(command: list[str], *, stack: Stack | None = None, timeout: float = 120.0) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(
        command, capture_output=True, text=True, timeout=timeout, check=False,
        env=environment(stack) if stack is not None else dict(os.environ), cwd=EVALUATION_ROOT,
    )


def compose(stack: Stack, *arguments: str) -> list[str]:
    return [
        "docker", "compose", "-p", stack.project, "-f", str(COMPOSE_FILE),
        "--profile", "validation", *arguments,
    ]


def compose_down(stack: Stack, *, volumes: bool, timeout: float = 300.0) -> "subprocess.CompletedProcess[str]":
    extra = ["--volumes", "--remove-orphans"] if volumes else []
    started = time.monotonic()
    result = run(compose(stack, "down", *extra), stack=stack, timeout=timeout)
    event(
        "docker compose down", project=stack.project, volumes=volumes,
        exit_code=result.returncode, seconds=round(time.monotonic() - started, 1),
    )
    return result


def compose_up(stack: Stack, *, build: bool = False, wait_timeout: int = UP_TIMEOUT_SECONDS) -> "subprocess.CompletedProcess[str]":
    arguments = ["up", "-d"] + (["--build"] if build else []) + ["--wait", "--wait-timeout", str(wait_timeout)]
    event("docker compose up", project=stack.project, build=build, wait_timeout_s=wait_timeout)
    started = time.monotonic()
    result = run(
        compose(stack, *arguments), stack=stack,
        timeout=wait_timeout + (900 if build else 120),
    )
    event(
        "docker compose up returned", project=stack.project, exit_code=result.returncode,
        seconds=round(time.monotonic() - started, 1),
    )
    return result


def service_health(stack: Stack, runner: Runner = run) -> dict[str, str]:
    result: dict[str, str] = {}
    for label, container in stack.services.items():
        inspected = runner(["docker", "inspect", "--format", "{{.State.Health.Status}}", container], timeout=30)
        result[label] = inspected.stdout.strip() if inspected.returncode == 0 else "missing"
    return result


def image_ids(stack: Stack, runner: Runner = run) -> dict[str, str]:
    result: dict[str, str] = {}
    for label, container in stack.services.items():
        inspected = runner(["docker", "inspect", "--format", "{{.Image}}", container], timeout=30)
        result[label] = inspected.stdout.strip() if inspected.returncode == 0 else ""
    return result


def classify_provisioning(log_text: str) -> str:
    """Read the backend log the way the deployment contract defines the outcome."""
    if any(marker in log_text for marker in FAILED):
        return "failed"
    if LOADED in log_text:
        return "loaded"
    if ALREADY in log_text and STARTED in log_text:
        return "already_loaded"
    return "not_seen"


def await_provisioning(
    stack: Stack, *, runner: Runner | None = None, timeout: float = PROVISION_TIMEOUT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    call = runner if runner is not None else (lambda command, timeout=0: run(command, stack=stack, timeout=timeout))
    started = time.monotonic()
    deadline = started + timeout
    outcome = "not_seen"
    waiting = Every(30.0)
    while time.monotonic() < deadline:
        logs = call(["docker", "logs", stack.backend_container], timeout=60)
        outcome = classify_provisioning((logs.stdout or "") + (logs.stderr or ""))
        if outcome != "not_seen":
            return outcome
        if waiting.due():
            event(
                "waiting for the backend to report the ontology provisioned",
                container=stack.backend_container, waited_s=round(time.monotonic() - started),
            )
        sleep(3.0)
    return outcome


def docker_versions() -> dict[str, str]:
    compose_version = run(["docker", "compose", "version", "--short"], timeout=30)
    engine = run(["docker", "version", "--format", "{{.Server.Version}}"], timeout=30)
    return {
        "platform": platform.platform(),
        "docker_compose": compose_version.stdout.strip(),
        "docker_engine": engine.stdout.strip(),
    }


def seed_fixtures(stack: Stack) -> list[dict[str, Any]]:
    """Create the five fixture companies and their accounts through the application API.

    The password-free record under ``outputs/supporting/`` belongs to the shared
    seeding step and is deliberately not rewritten here: a supporting study seeds
    a stack of its own, and overwriting that record would hand another objective
    identifiers from a database it never used.
    """
    client = ApiClient(stack.api_url, timeout=60.0)
    return seed_validation_fixtures(client, load_fixture_config())


@contextmanager
def started_stack(stack: Stack, *, build: bool = True, seed: bool = True) -> Iterator[dict[str, Any]]:
    """Bring ``stack`` up from one command, seed it, and take it down again.

    ``ARROWMAPPER_SUPPORTING_REUSE_STACK=1`` runs against a stack that is already
    up instead, for debugging; the study then records that in its limitations.
    """
    if reuse_existing_stack():
        event("reusing the stack that is already up", project=stack.project)
        yield {"reused": True, "accounts": seed_fixtures(stack) if seed else [], "provisioning": "not_checked"}
        return
    current().stage("starting_stack", project=stack.project, api=stack.api_url)
    compose_down(stack, volumes=True)
    started = time.monotonic()
    up = compose_up(stack, build=build)
    if up.returncode != 0:
        compose_down(stack, volumes=True)
        raise RuntimeError(f"{stack.project} did not come up: {up.stderr.strip()[-600:]}")
    provisioning = await_provisioning(stack)
    if provisioning not in {"loaded", "already_loaded"}:
        compose_down(stack, volumes=True)
        raise RuntimeError(f"{stack.project} came up without its ontology provisioned: {provisioning}")
    event("stack healthy and provisioned", seconds=round(time.monotonic() - started, 1), provisioning=provisioning)
    current().progress(stack_ready_s=round(time.monotonic() - started, 1), provisioning=provisioning)
    record = {
        "reused": False,
        "project": stack.project,
        "seconds_to_provisioned": round(time.monotonic() - started, 1),
        "provisioning": provisioning,
        "service_health": service_health(stack),
        "images": image_ids(stack),
        "host": docker_versions(),
        "accounts": [],
    }
    try:
        if seed:
            current().stage("seeding_fixtures", companies=5)
            record["accounts"] = seed_fixtures(stack)
        yield record
    finally:
        if os.environ.get("ARROWMAPPER_VALIDATION_KEEP_STACK") == "1":
            event("leaving the stack up as requested", project=stack.project)
        else:
            current().stage("removing_stack", project=stack.project)
            compose_down(stack, volumes=True)


# --------------------------------------------------------------------------
# Registered configuration
# --------------------------------------------------------------------------

def load_json_config(name: str) -> dict[str, Any]:
    path = CONFIG_ROOT / name
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise ValueError(f"invalid supporting configuration: {path}")
    return value


def registered_study() -> dict[str, Any]:
    prereg = json.loads((CONFIG_ROOT / "preregistration.yaml").read_text(encoding="utf-8"))
    return next(item for item in prereg["studies"] if item.get("id") == STUDY_ID)


def verify_supporting_config_hashes() -> list[str]:
    """Refuse to run when a registered supporting configuration file that carries a hash differs from it.

    The registered cases, their expected status codes and the decisions of the
    plan's §11.12 live in ``config/supporting_cases.yaml`` rather than in the
    study script. That file changes during development, so it carries no hash;
    a hash that is registered is still enforced, and the paths checked are returned.
    """
    study = registered_study()
    checked: list[str] = []
    for item in study["inputs"]:
        path = str(item.get("path", ""))
        if "sha256" not in item or not path.startswith("Evaluation/validation/config/"):
            continue
        actual = hashlib.sha256((REPO_ROOT / path).read_bytes()).hexdigest()
        if actual != item.get("sha256"):
            raise RuntimeError(f"supporting registered input hash mismatch: {path}")
        checked.append(path)
    return checked


def require_supporting_environment(stack: Stack, *, allow_reuse: bool = False) -> dict[str, Any]:
    """Apply the study's own stack targets and check every guard before anything runs."""
    apply_stack_environment(stack, allow_reuse=allow_reuse)
    target = require_test_database()
    if os.environ.get("ARROWMAPPER_VALIDATION_API_URL", "").rstrip("/").endswith(":8000"):
        raise RuntimeError("the supporting studies refuse the ordinary application port")
    return {"database": target.database, "registered_configuration": verify_supporting_config_hashes()}


def supporting_seeds() -> list[int]:
    data = json.loads((CONFIG_ROOT / "seeds.yaml").read_text(encoding="utf-8"))
    seeds = data.get("groups", {}).get("supporting", [])
    if len(seeds) != 10:
        raise ValueError("the supporting objective requires exactly ten registered seeds")
    return [int(seed) for seed in seeds]


def write_supporting(
    name: str, *, observations: Any, metrics: Any, verdict: str,
    seeds: Sequence[int] = (), limitations: Sequence[str] = (),
) -> Path:
    return write_evidence(
        OUTPUT_ROOT / name, study_id=STUDY_ID, observations=observations, metrics=metrics,
        verdict_value=verdict, seeds=list(seeds), limitations=list(limitations),
    )


# --------------------------------------------------------------------------
# API client
# --------------------------------------------------------------------------

class SupportingApiClient(Ro4ApiClient):
    """The client the supporting studies probe with.

    ``send`` is an ordinary authenticated call. ``raw`` sends exactly the token
    it is given, or none, and never renews a session: a probe that expects 401
    must observe the 401 rather than have the client quietly log in again and
    retry, which is what the inherited client does for a genuine expiry.
    """

    def login_account(self, email: str, password: str, role: str = "user") -> dict[str, str]:
        self._fixture_account = {"email": email, "password": password, "role": role}
        self._fixture_role = role
        self._login_fixture(role)
        return {"email": email, "role": role}

    def send(self, method: str, path: str, *, payload: Any = None, timeout: float | None = None) -> dict[str, Any]:
        kwargs: dict[str, Any] = {}
        if payload is not None:
            kwargs["json"] = payload
        if timeout is not None:
            kwargs["timeout"] = timeout
        return _observed(self._api_request(method, path, **kwargs))

    def raw(
        self, method: str, path: str, *, token: str | None = None, payload: Any = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        response = self.session.request(
            method, f"{self.api_url}{path}", headers=headers,
            json=payload, timeout=timeout or self.timeout,
        )
        return _observed(response)


def _observed(response: Any) -> dict[str, Any]:
    try:
        body: Any = response.json() if response.content else None
    except ValueError:
        body = response.text
    return {"status": response.status_code, "body": body}


def comparable(result: Mapping[str, Any]) -> tuple[int, str]:
    """What a refusal reveals: its status and its body, verbatim.

    Two refusals are indistinguishable when this is equal, which is the whole
    mechanism of the non-disclosure check: a refusal that cannot be told apart
    from the refusal for a thing that does not exist cannot be used to discover
    what exists. Timing is not measured.
    """
    return result["status"], json.dumps(result["body"], sort_keys=True, default=str)


def body_detail(result: Mapping[str, Any]) -> str | None:
    body = result.get("body")
    return str(body.get("detail")) if isinstance(body, dict) and "detail" in body else None


# --------------------------------------------------------------------------
# Tokens the application must refuse
# --------------------------------------------------------------------------

def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def mint_token(payload: Mapping[str, Any], secret: str) -> str:
    """Sign an HS256 JWT, so the study can present a token the application must refuse.

    Used only for the negative controls: a token whose ``exp`` has passed and a
    token signed with another secret. Nothing here grants access.
    """
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    claims = _b64(json.dumps(dict(payload), separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{header}.{claims}".encode("ascii")
    signature = _b64(hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest())
    return f"{header}.{claims}.{signature}"


def validation_secret() -> str:
    """The secret the validation stack is configured with (compose default included)."""
    return os.environ.get("ARROWMAPPER_VALIDATION_SECRET_KEY", "validation-only-secret")


# --------------------------------------------------------------------------
# Guarded fixture writes the API cannot make
# --------------------------------------------------------------------------

@contextmanager
def database() -> Iterator[Any]:
    target = require_test_database()
    try:
        import psycopg2
    except ImportError as exc:  # pragma: no cover - environment guard
        raise RuntimeError("psycopg2 is required for the supporting fixture writes") from exc
    connection = psycopg2.connect(target.url)
    try:
        assert_connected_test_database(connection, target)
        yield connection
    finally:
        connection.close()


def update_probe_account(connection: Any, user_id: str, email_prefix: str, **fields: str) -> None:
    """Change one of the study's own generated accounts, and nothing else.

    Two registered cases need state no endpoint creates: an account whose
    company changed (T42) and an account whose status is not ``active`` (T44,
    T48). The update is restricted to the accounts this study signed up itself,
    identified by their generated e-mail prefix, so a fixture account or a real
    user can never be the target.
    """
    allowed = {"company_id", "status"}
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"refusing to update {sorted(unknown)} on a probe account")
    if not fields:
        raise ValueError("no fields to update")
    if not email_prefix:
        raise ValueError("refusing an unrestricted probe-account update")
    assignments = ", ".join(f"{name} = %s" for name in sorted(fields))
    parameters = tuple(fields[name] for name in sorted(fields)) + (user_id, f"{email_prefix}%")
    with connection.cursor() as cursor:
        cursor.execute(
            f'UPDATE "user" SET {assignments} WHERE user_id = %s AND email LIKE %s',  # noqa: S608 - names are allow-listed
            parameters,
        )
        if cursor.rowcount != 1:
            connection.rollback()
            raise RuntimeError(f"refusing a probe-account update that matched {cursor.rowcount} row(s)")
    connection.commit()


def count_null_user_audit_rows(connection: Any) -> int:
    """Audit rows no standard user can see, because the audit list inner-joins the user."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM audit_log WHERE user_id IS NULL")
        row = cursor.fetchone()
    return int(row[0]) if row and row[0] is not None else 0
