"""Guarded HTTP clients for the stateful RO1 evaluation."""

from __future__ import annotations

import ipaddress
import base64
import binascii
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse

try:
    import requests
except ImportError as exc:  # pragma: no cover - environment guard
    requests = None  # type: ignore[assignment]
    _REQUESTS_IMPORT_ERROR = exc
else:
    _REQUESTS_IMPORT_ERROR = None

from validation.common.ro1 import Graph, Ro1Error, parse_turtle
from validation.common.test_database import require_test_database
from validation.seed_test_data import load_fixture_config, validate_validation_api_url

# One ontology load can make the backend delete a class's earlier mappings and then upload the file,
# each allowed GRAPHDB_LOAD_TIMEOUT seconds (600 in the validation stack). The client waits longer than both.
LOAD_REQUEST_TIMEOUT = float(os.environ.get("ARROWMAPPER_VALIDATION_LOAD_TIMEOUT", "1500"))


def _require_requests() -> None:
    if _REQUESTS_IMPORT_ERROR is not None:
        raise Ro1Error("requests is required for stateful RO1 evaluation") from _REQUESTS_IMPORT_ERROR


def validate_graphdb_url(url: str, environment: Mapping[str, str] | None = None) -> str:
    values = os.environ if environment is None else environment
    parsed = urlparse(url)
    if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password:
        raise Ro1Error("validation GraphDB URL must be an unauthenticated HTTP URL")
    try:
        loopback = parsed.hostname.lower() == "localhost" or ipaddress.ip_address(parsed.hostname).is_loopback
    except ValueError:
        loopback = False
    if not loopback:
        raise Ro1Error("refusing a non-loopback GraphDB target")
    expected_port = int(values.get("ARROWMAPPER_VALIDATION_GRAPHDB_PORT", "7300"))
    if parsed.port == 7200:
        raise Ro1Error("refusing the ordinary ArrowMapper GraphDB port 7200")
    if parsed.port != expected_port:
        raise Ro1Error(f"refusing GraphDB port {parsed.port!r}; expected {expected_port}")
    return url.rstrip("/")


class Ro1ApiClient:
    def __init__(
        self,
        *,
        api_url: str,
        graphdb_url: str,
        repository: str,
        timeout: float = 60.0,
    ) -> None:
        _require_requests()
        require_test_database()
        self.api_url = validate_validation_api_url(api_url)
        self.graphdb_url = validate_graphdb_url(graphdb_url)
        if not repository.lower().endswith("_test"):
            raise Ro1Error("validation GraphDB repository name must end in '_test'")
        self.repository = repository
        self.timeout = timeout
        self.session = requests.Session()
        self.token: str | None = None
        self.refresh_token: str | None = None
        self._token_expires_at: float | None = None
        self._refresh_expires_at: float | None = None
        self._fixture_account: dict[str, str] | None = None
        # A client keeps the role it logged in with. Token renewal re-logs in,
        # and the application separates administrator endpoints from
        # engineer-facing ones, so silently renewing as a different role would
        # change the subject of a measurement part way through a run.
        self._fixture_role = "admin"
        self.login_count = 0
        self.token_refresh_count = 0
        self.failed_token_refresh_count = 0
        self.unexpected_401_count = 0
        # Ontology loads and the extra attempts they needed. A load that only
        # succeeded on its third attempt is otherwise indistinguishable from one
        # that succeeded at once, so both counts reach the evidence.
        self.load_count = 0
        self.load_retry_count = 0

    @classmethod
    def from_environment(cls) -> "Ro1ApiClient":
        return cls(
            api_url=os.environ.get("ARROWMAPPER_VALIDATION_API_URL", "http://localhost:8100"),
            graphdb_url=os.environ.get("ARROWMAPPER_VALIDATION_GRAPHDB_URL", "http://localhost:7300"),
            repository=os.environ.get(
                "ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY", "pca_rdl_validation_test"
            ),
            timeout=float(os.environ.get("ARROWMAPPER_VALIDATION_HTTP_TIMEOUT", "60")),
        )

    def _headers(self, *, accept: str = "application/json") -> dict[str, str]:
        headers = {"Accept": accept}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    @staticmethod
    def _jwt_expiry(token: str) -> float | None:
        """Read the unverified expiry only to decide when to request a fresh token."""
        try:
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            decoded = json.loads(base64.urlsafe_b64decode(payload).decode("utf-8"))
            return float(decoded["exp"])
        except (IndexError, KeyError, TypeError, ValueError, UnicodeDecodeError, binascii.Error):
            return None

    def _refresh_margin(self) -> float:
        return float(os.environ.get("ARROWMAPPER_VALIDATION_TOKEN_REFRESH_MARGIN", "60"))

    def _token_is_stale(self) -> bool:
        if self.token is None:
            return True
        if self._token_expires_at is None:
            return False
        return time.time() >= self._token_expires_at - self._refresh_margin()

    def _store_tokens(self, payload: Mapping[str, Any]) -> None:
        self.token = str(payload["access_token"])
        self._token_expires_at = self._jwt_expiry(self.token)
        refresh = payload.get("refresh_token")
        if refresh:
            self.refresh_token = str(refresh)
            self._refresh_expires_at = self._jwt_expiry(self.refresh_token)

    def _try_token_refresh(self) -> bool:
        """Renew the access token the way the application's own client does.

        ArrowMapper issues a refresh token alongside every access token and
        exposes ``POST /api/v1/auth/refresh``.  Using it here means the run
        exercises the deployed renewal path instead of replaying the fixture
        password, and it keeps the recorded counts honest: a renewal and a
        re-authentication are different events.
        """
        if not self.refresh_token:
            return False
        if (
            self._refresh_expires_at is not None
            and time.time() >= self._refresh_expires_at - self._refresh_margin()
        ):
            return False
        try:
            response = self.session.post(
                f"{self.api_url}/api/v1/auth/refresh",
                json={"current_token": self.refresh_token},
                timeout=self.timeout,
            )
        except requests.RequestException:
            self.failed_token_refresh_count += 1
            return False
        if response.status_code != 200:
            self.failed_token_refresh_count += 1
            return False
        self._store_tokens(response.json())
        self.token_refresh_count += 1
        return True

    def _ensure_authenticated(self) -> None:
        if not self._token_is_stale():
            return
        if self.token is not None and self._try_token_refresh():
            return
        self._login_fixture(self._fixture_role)

    def _api_request(self, method: str, path: str, **kwargs: Any) -> "requests.Response":
        """Send one authenticated API request and recover once from an expired JWT."""
        self._ensure_authenticated()
        accept = kwargs.pop("accept", "application/json")
        timeout = kwargs.pop("timeout", self.timeout)
        response = self.session.request(
            method,
            f"{self.api_url}{path}",
            headers=self._headers(accept=accept),
            timeout=timeout,
            **kwargs,
        )
        if response.status_code == 401:
            self.unexpected_401_count += 1
            if not self._try_token_refresh():
                self._login_fixture(self._fixture_role)
            response = self.session.request(
                method,
                f"{self.api_url}{path}",
                headers=self._headers(accept=accept),
                timeout=timeout,
                **kwargs,
            )
        return response

    def login_fixture_admin(self) -> dict[str, str]:
        """Log in as the Company A administrator, who defines templates."""
        return self._login_fixture("admin")

    def login_fixture_user(self) -> dict[str, str]:
        """Log in as the Company A standard user, the engineer the editor serves.

        The application reserves some endpoints for non-administrators --
        `mapped-classes-with-labels` answers 403 for an administrator -- so a
        study that observes what an engineer is offered has to ask as one.
        """
        return self._login_fixture("user")

    def _login_fixture(self, role: str) -> dict[str, str]:
        if self._fixture_account is None or self._fixture_role != role:
            config = load_fixture_config()
            self._fixture_account = next(
                account
                for company in config["companies"]
                for account in company["accounts"]
                if company["company_name"] == "Company A" and account["role"] == role
            )
            self._fixture_role = role
        account = self._fixture_account
        # Signing in changes nothing but the session, so a transport failure or a
        # 5xx can be retried safely. A refusal (4xx) is a real answer and is not.
        attempts = int(os.environ.get("ARROWMAPPER_VALIDATION_LOGIN_RETRIES", "4"))
        response = None
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                response = self.session.post(
                    f"{self.api_url}/api/v1/auth/login",
                    json={"email": account["email"], "password": account["password"]},
                    timeout=self.timeout,
                )
            except requests.RequestException as exc:
                response, last_error = None, exc
            else:
                if response.status_code < 500:
                    break
                last_error = Ro1Error(f"login returned HTTP {response.status_code}")
            if attempt + 1 < attempts:
                time.sleep(min(0.5 * (2**attempt), 8.0))
        if response is None:
            raise Ro1Error(f"login failed after {attempts} attempts: {last_error}")
        response.raise_for_status()
        self._store_tokens(response.json())
        self.login_count += 1
        return {"email": account["email"], "role": account["role"]}

    @property
    def reauthentication_count(self) -> int:
        """Full password logins beyond the first one."""
        return max(0, self.login_count - 1)

    @property
    def authentication_refresh_count(self) -> int:
        """Deprecated alias kept so older evidence readers do not break.

        Earlier runs reported ``login_count - 1`` under this name even though
        no refresh endpoint was called.  New evidence should read
        ``token_refresh_count`` and ``reauthentication_count`` instead.
        """
        return self.reauthentication_count

    def json_request(
        self,
        method: str,
        path: str,
        *,
        payload: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        expected: tuple[int, ...] = (200,),
    ) -> Any:
        response = self._api_request(
            method,
            path,
            json=payload,
            params=params,
        )
        if response.status_code not in expected:
            raise Ro1Error(f"{method} {path} returned HTTP {response.status_code}: {response.text[:500]}")
        return response.json() if response.content else None

    def generate(self, *, name: str, mapped_classes: list[dict[str, Any]]) -> dict[str, Any]:
        return self.json_request(
            "POST",
            "/api/v1/ontology/generate",
            payload={"name": name, "mapped_classes": mapped_classes},
        )

    def observe_generate(self, *, name: str, mapped_classes: list[dict[str, Any]]) -> dict[str, Any]:
        """Call the generation boundary without converting an expected rejection into an exception."""
        response = self._api_request(
            "POST",
            "/api/v1/ontology/generate",
            json={"name": name, "mapped_classes": mapped_classes},
        )
        try:
            body: Any = response.json()
        except ValueError:
            body = response.text
        return {
            "status_code": response.status_code,
            "body": body,
            "content_type": response.headers.get("content-type"),
        }

    def download(self, file_id: str) -> tuple[bytes, dict[str, str]]:
        response = self._api_request(
            "GET",
            f"/api/v1/ontology/download/{file_id}",
            accept="text/turtle",
        )
        if response.status_code != 200:
            raise Ro1Error(f"ontology download returned HTTP {response.status_code}: {response.text[:500]}")
        return response.content, {key.lower(): value for key, value in response.headers.items()}

    def list_files(self, *, limit: int = 10000) -> dict[str, Any]:
        return self.json_request("GET", "/api/v1/ontology/files", params={"skip": 0, "limit": limit})

    def load_file(self, path: Path | str, *, named_graph: str, source: str) -> dict[str, Any]:
        """POST one ontology file, retrying an expired JWT or a transient 5xx.

        The backend's delete-then-insert load occasionally hits the GraphDB
        client's 30s timeout under the sustained write load of a full RO1
        round-trip run, surfacing as a generic 500. Retrying the same load is
        safe (the cleanup step is idempotent per class) and only 5xx responses
        are retried, so a real application error still fails immediately.
        """
        source_path = Path(path)
        self._ensure_authenticated()
        attempts = int(os.environ.get("ARROWMAPPER_VALIDATION_LOAD_RETRIES", "4"))
        response = None
        for attempt in range(attempts):
            with source_path.open("rb") as handle:
                response = self.session.post(
                    f"{self.api_url}/api/v1/ontology/load",
                    headers=self._headers(),
                    files={"pca_file": (source_path.name, handle, "text/turtle")},
                    data={"source": source, "named_graph": named_graph},
                    timeout=max(self.timeout, LOAD_REQUEST_TIMEOUT),
                )
            if response.status_code == 401 and attempt + 1 < attempts:
                self.unexpected_401_count += 1
                self.load_retry_count += 1
                if not self._try_token_refresh():
                    self._login_fixture(self._fixture_role)
                continue
            if response.status_code >= 500 and attempt + 1 < attempts:
                self.load_retry_count += 1
                time.sleep(min(1.0 * (2**attempt), 8.0))
                continue
            break
        self.load_count += 1
        if response.status_code != 200:
            raise Ro1Error(f"ontology load returned HTTP {response.status_code}: {response.text[:500]}")
        return response.json()

    def class_mappings(self, class_uri: str) -> dict[str, Any]:
        return self.json_request(
            "GET", "/api/v1/ontology/class-mappings", params={"class_uri": class_uri}
        )

    def mapped_classes_with_labels(self) -> list[dict[str, str]]:
        """The class list the guided editor offers, as `CascadingDropdowns.jsx` reads it."""
        result = self.json_request("GET", "/api/v1/ontology/mapped-classes-with-labels")
        return list(result.get("mapped_classes", []))

    def all_qualities(self) -> dict[str, Any]:
        return self.json_request("GET", "/api/v1/ontology/pca-rdl/all-qualities")

    def named_graphs(self) -> list[dict[str, str]]:
        result = self.json_request("GET", "/api/v1/ontology/named-graphs")
        return list(result.get("named_graphs", []))

    def custom_status(self, named_graph: str) -> dict[str, Any]:
        return self.json_request(
            "GET", "/api/v1/ontology/custom-status", params={"named_graph": named_graph}
        )

    @property
    def sparql_endpoint(self) -> str:
        return f"{self.graphdb_url}/repositories/{self.repository}"

    def sparql_select(self, query: str) -> list[dict[str, Any]]:
        response = self._graphdb_request(query, accept="application/sparql-results+json")
        return list(response.json().get("results", {}).get("bindings", []))

    def drop_graph(self, named_graph: str) -> None:
        """Remove one named graph from the validation repository.

        This is the only write this client makes directly to GraphDB rather than
        through the application, and it exists for teardown between objectives:
        a study that must observe a store containing only its own uploads cannot
        do so if a previous objective's graphs are still present. It is refused
        unless the target looks like one of the evaluation's own graphs, so a
        mistyped argument cannot drop a pinned reference graph. DROP GRAPH is
        idempotent, so transient GraphDB timeouts and 5xx responses can be
        retried safely; a timed-out first request may already have completed on
        the server before the retry arrives.
        """
        if not named_graph.startswith("urn:arrowmapper:validation:"):
            raise Ro1Error(f"refusing to drop a non-validation named graph: {named_graph}")
        if ">" in named_graph or "<" in named_graph:
            raise Ro1Error(f"refusing an unsafe named graph IRI: {named_graph}")
        attempts = int(os.environ.get("ARROWMAPPER_VALIDATION_GRAPHDB_RETRIES", "7"))
        response = None
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                # Removing statements from a reasoned repository forces the ruleset
                # to retract everything that depended on them, so a drop costs
                # about what the matching load cost. The budget is therefore
                # longer than a query's and can be raised for a slow host.
                response = self.session.post(
                    f"{self.sparql_endpoint}/statements",
                    data={"update": f"DROP GRAPH <{named_graph}>"},
                    timeout=max(
                        self.timeout,
                        float(os.environ.get("ARROWMAPPER_VALIDATION_DROP_TIMEOUT", "900")),
                    ),
                )
            except requests.RequestException as exc:
                last_error = exc
            else:
                if response.status_code < 500:
                    break
                last_error = Ro1Error(
                    f"dropping {named_graph} returned HTTP {response.status_code}: "
                    f"{response.text[:300]}"
                )
            if attempt + 1 < attempts:
                time.sleep(min(0.5 * (2**attempt), 8.0))
        if response is None:
            raise Ro1Error(
                f"dropping {named_graph} failed after {attempts} attempts: {last_error}"
            )
        if response.status_code >= 400:
            raise Ro1Error(
                f"dropping {named_graph} failed after {attempts} attempts with HTTP "
                f"{response.status_code}: "
                f"{response.text[:300]}"
            )

    def _graphdb_request(self, query: str, *, accept: str) -> "requests.Response":
        attempts = int(os.environ.get("ARROWMAPPER_VALIDATION_GRAPHDB_RETRIES", "7"))
        response = None
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                response = self.session.post(
                    self.sparql_endpoint,
                    data={"query": query},
                    headers={"Accept": accept},
                    timeout=max(self.timeout, 180.0),
                )
            except requests.RequestException as exc:
                last_error = exc
            else:
                if response.status_code < 500:
                    break
                last_error = Ro1Error(
                    f"GraphDB returned HTTP {response.status_code}: {response.text[:500]}"
                )
            if attempt + 1 < attempts:
                time.sleep(min(0.5 * (2**attempt), 8.0))
        if response is None:
            raise Ro1Error(f"GraphDB request failed after {attempts} attempts: {last_error}")
        if response.status_code >= 400:
            raise Ro1Error(
                f"GraphDB request failed after {attempts} attempts with HTTP "
                f"{response.status_code}: {response.text[:500]}"
            )
        return response

    def construct(self, query: str) -> "Graph":
        response = self._graphdb_request(query, accept="text/turtle")
        return parse_turtle(response.content)

    def class_graph(self, named_graph: str, class_uri: str) -> "Graph":
        return self.construct(
            f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            CONSTRUCT {{ <{class_uri}> rdfs:subClassOf ?restriction . ?restriction ?p ?o . }}
            WHERE {{ GRAPH <{named_graph}> {{
                <{class_uri}> rdfs:subClassOf ?restriction .
                ?restriction ?p ?o .
            }} }}
            """
        )

    def named_graph_digest(self, named_graph: str) -> str:
        """Return a stable same-store fingerprint without RDF blank-node canonicalisation.

        GraphDB's persisted blank-node identifiers are included deliberately.  The
        digest is used only for the before/after stability invariant on the same
        named graph and repository; small generated graphs still use RDF graph
        isomorphism through ``class_graph``.
        """
        rows = self.sparql_select(
            f"SELECT ?s ?p ?o WHERE {{ GRAPH <{named_graph}> {{ ?s ?p ?o }} }}"
        )
        encoded: list[str] = []
        for row in rows:
            terms = []
            for name in ("s", "p", "o"):
                term = row[name]
                terms.append(
                    json.dumps(
                        {
                            "type": term.get("type"),
                            "value": term.get("value"),
                            "datatype": term.get("datatype"),
                            "lang": term.get("xml:lang"),
                        },
                        sort_keys=True,
                        ensure_ascii=False,
                        separators=(",", ":"),
                    )
                )
            encoded.append("\u001f".join(terms))
        digest = hashlib.sha256()
        for triple in sorted(encoded):
            digest.update(triple.encode("utf-8"))
            digest.update(b"\n")
        return f"graphdb-term-v1:{len(encoded)}:{digest.hexdigest()}"

    def restriction_graphs_for_class(self, class_uri: str) -> set[str]:
        rows = self.sparql_select(
            f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            PREFIX owl: <http://www.w3.org/2002/07/owl#>
            SELECT DISTINCT ?g WHERE {{ GRAPH ?g {{
              <{class_uri}> rdfs:subClassOf ?r .
              ?r a owl:Restriction ; owl:onProperty ?p ; owl:someValuesFrom ?f .
            }} }}
            """
        )
        return {str(row["g"]["value"]) for row in rows}

    def inferred_restrictions_for_class(self, class_uri: str) -> set[tuple[str, str]]:
        """Read GraphDB's repository-wide inferred restriction closure directly."""
        rows = self.sparql_select(
            f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            PREFIX owl: <http://www.w3.org/2002/07/owl#>
            SELECT DISTINCT ?p ?f WHERE {{
              <{class_uri}> rdfs:subClassOf ?r .
              ?r a owl:Restriction ; owl:onProperty ?p ; owl:someValuesFrom ?f .
            }}
            """
        )
        return {(str(row["p"]["value"]), str(row["f"]["value"])) for row in rows}

    def retrievable_restrictions_for_class(self, class_uri: str) -> set[tuple[str, str]]:
        """Independent SPARQL oracle for the labelled restrictions exposed by the API.

        Matches the retrieval the application performs: restrictions asserted in a
        template graph for this class or for one of its named superclasses. The
        upward walk stays outside ``GRAPH`` so inherited mappings are included,
        and ``isIRI`` holds it to named classes, excluding the anonymous
        restriction nodes through which the store would otherwise offer a broader
        filler term. ``?f rdfs:label ?label`` is read outside the graph scope
        because labels live in the reference ontology, which the ontology-graph
        filter excludes.
        """
        rows = self.sparql_select(
            f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            PREFIX owl: <http://www.w3.org/2002/07/owl#>
            SELECT DISTINCT ?p ?f WHERE {{
              <{class_uri}> rdfs:subClassOf* ?mappedClass .
              FILTER(isIRI(?mappedClass))
              GRAPH ?g {{
                ?mappedClass rdfs:subClassOf ?r .
                ?r a owl:Restriction ; owl:onProperty ?p ; owl:someValuesFrom ?f .
              }}
              FILTER NOT EXISTS {{
                GRAPH ?g {{ ?ontology a owl:Ontology }}
              }}
              ?f rdfs:label ?label .
            }}
            """
        )
        return {(str(row["p"]["value"]), str(row["f"]["value"])) for row in rows}


def write_download(path: Path | str, content: bytes) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    return destination
