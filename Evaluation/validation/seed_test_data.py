#!/usr/bin/env python3
"""Create deterministic companies and users in the isolated validation stack.

The workflow intentionally follows ``Evaluation/Testing/seed_test_data.py``:
authenticate as the startup-created System administrator, create companies
through the application API, sign users up through the application API, and
promote the configured company administrators through the user-management API.
It is idempotent so the named validation volume can be reused while debugging.
"""

from __future__ import annotations

import ipaddress
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from validation.common.test_database import require_test_database


CONFIG_PATH = Path(__file__).resolve().parent / "config" / "test_fixtures.yaml"
# A stack that runs beside others (the RO4 studies each have one) writes its record elsewhere, so the
# record of the shared stack is not overwritten by accounts that belong to a stack that is then removed.
RESULT_PATH = Path(
    os.environ.get("ARROWMAPPER_VALIDATION_FIXTURE_RECORD")
    or Path(__file__).resolve().parent / "outputs" / "supporting" / "test_fixtures.json"
)
DUPLICATE_EMAIL_DETAIL = "User with this email already exists"


class ValidationSeedError(RuntimeError):
    """Raised when validation fixtures cannot be created or verified."""


def load_fixture_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    companies = config.get("companies")
    if not isinstance(companies, list) or len(companies) != 5:
        raise ValidationSeedError("fixture configuration must define exactly five companies")

    company_names: set[str] = set()
    account_emails: set[str] = set()
    for company in companies:
        name = company.get("company_name")
        if not isinstance(name, str) or not name.strip() or name in company_names:
            raise ValidationSeedError("fixture company names must be non-empty and unique")
        company_names.add(name)
        accounts = company.get("accounts")
        if not isinstance(accounts, list) or {a.get("role") for a in accounts} != {"user", "admin"}:
            raise ValidationSeedError(f"{name} must define one user and one administrator")
        if len(accounts) != 2:
            raise ValidationSeedError(f"{name} must define exactly two accounts")
        for account in accounts:
            required = ("email", "password", "full_name", "role")
            if any(not isinstance(account.get(field), str) or not account[field] for field in required):
                raise ValidationSeedError(f"{name} contains an incomplete account")
            email = account["email"].lower()
            if email in account_emails:
                raise ValidationSeedError(f"duplicate fixture email: {email}")
            account_emails.add(email)
    return config


def validate_validation_api_url(url: str, environment: Mapping[str, str] | None = None) -> str:
    """Accept only the loopback port assigned to the validation backend."""
    values = os.environ if environment is None else environment
    parsed = urlparse(url)
    if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password:
        raise ValidationSeedError("validation API URL must be an unauthenticated HTTP loopback URL")
    try:
        loopback = parsed.hostname.lower() == "localhost" or ipaddress.ip_address(parsed.hostname).is_loopback
    except ValueError:
        loopback = False
    if not loopback:
        raise ValidationSeedError("refusing to seed a non-loopback API")
    expected_port = int(values.get("ARROWMAPPER_VALIDATION_BACKEND_PORT", "8100"))
    if parsed.port == 8000:
        raise ValidationSeedError("refusing the ordinary ArrowMapper backend port 8000")
    if parsed.port != expected_port:
        raise ValidationSeedError(
            f"refusing API port {parsed.port!r}; validation backend port is {expected_port}"
        )
    return url.rstrip("/")


class ApiClient:
    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base_url = base_url
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        query: Mapping[str, Any] | None = None,
        payload: Mapping[str, Any] | None = None,
        expected: tuple[int, ...] = (200,),
    ) -> tuple[int, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urlencode(query)}"
        headers = {"Accept": "application/json"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                status = response.status
                raw = response.read()
        except HTTPError as error:
            status = error.code
            raw = error.read()
        except URLError as error:
            raise ValidationSeedError(f"cannot reach validation API at {url}: {error.reason}") from error
        try:
            result = json.loads(raw.decode("utf-8")) if raw else None
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValidationSeedError(f"validation API returned non-JSON data for {method} {path}") from error
        if status not in expected:
            raise ValidationSeedError(f"{method} {path} returned HTTP {status}: {result}")
        return status, result


def login(client: ApiClient, email: str, password: str) -> str:
    _, response = client.request(
        "POST", "/api/v1/auth/login", payload={"email": email, "password": password}
    )
    return str(response["access_token"])


def get_or_create_company(client: ApiClient, token: str, company: Mapping[str, Any]) -> str:
    _, companies = client.request(
        "GET", "/api/v1/companies", token=token, query={"skip": 0, "limit": 100}
    )
    existing = next((item for item in companies if item["company_name"] == company["company_name"]), None)
    if existing:
        print(f"  Reusing {company['company_name']} ({existing['company_id']}).")
        return str(existing["company_id"])
    _, created = client.request(
        "POST",
        "/api/v1/companies",
        token=token,
        payload={
            "company_name": company["company_name"],
            "contact_email": company.get("contact_email"),
            "contact_phone": company.get("contact_phone"),
        },
        expected=(201,),
    )
    print(f"  Created {company['company_name']} ({created['company_id']}).")
    return str(created["company_id"])


def find_user(client: ApiClient, token: str, company_id: str, email: str) -> dict[str, Any] | None:
    _, response = client.request(
        "GET",
        "/api/v1/users",
        token=token,
        query={"company_id": company_id, "search": email, "skip": 0, "limit": 50},
    )
    return next((user for user in response["users"] if user["email"].lower() == email.lower()), None)


def ensure_account(
    client: ApiClient,
    system_admin_token: str,
    company_id: str,
    account: Mapping[str, str],
) -> dict[str, Any]:
    status, response = client.request(
        "POST",
        "/api/v1/auth/signup",
        payload={
            "email": account["email"],
            "password": account["password"],
            "full_name": account["full_name"],
            "company_id": company_id,
        },
        expected=(200, 400),
    )
    if status == 200:
        user = response["user"]
        print(f"  Created {account['role']} {account['email']} ({user['user_id']}).")
    elif response.get("detail") == DUPLICATE_EMAIL_DETAIL:
        user = find_user(client, system_admin_token, company_id, account["email"])
        if user is None:
            raise ValidationSeedError(
                f"{account['email']} exists but does not belong to configured company {company_id}"
            )
        print(f"  Reusing {account['role']} {account['email']} ({user['user_id']}).")
    else:
        raise ValidationSeedError(f"cannot create {account['email']}: {response}")

    if user["role"] != account["role"]:
        _, user = client.request(
            "PATCH",
            f"/api/v1/users/{user['user_id']}/role",
            token=system_admin_token,
            payload={"role": account["role"]},
        )
        print(f"  Set {account['email']} role to {account['role']}.")
    return user


def seed_validation_fixtures(client: ApiClient, config: Mapping[str, Any], environment=None) -> list[dict[str, Any]]:
    values = os.environ if environment is None else environment
    system_admin = config["system_admin"]
    password = values.get(
        system_admin["password_environment_variable"], system_admin["default_password"]
    )
    token = login(client, system_admin["email"], password)
    created: list[dict[str, Any]] = []
    for company in config["companies"]:
        print(f"\n{company['company_name']}:")
        company_id = get_or_create_company(client, token, company)
        for account in company["accounts"]:
            user = ensure_account(client, token, company_id, account)
            created.append(
                {
                    "company_id": company_id,
                    "company_name": company["company_name"],
                    "user_id": user["user_id"],
                    "email": user["email"],
                    "role": user["role"],
                }
            )
    return created


def main() -> int:
    database = require_test_database()
    base_url = validate_validation_api_url(
        os.environ.get("ARROWMAPPER_VALIDATION_API_URL", "http://localhost:8100")
    )
    config = load_fixture_config()
    print("Seeding five validation companies with one user and one administrator each.")
    records = seed_validation_fixtures(ApiClient(base_url), config)
    result = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": database.database,
        "api_url": base_url,
        "company_count": len({record["company_id"] for record in records}),
        "account_count": len(records),
        "accounts": records,
    }
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nValidation fixtures ready: 5 companies and {len(records)} tenant accounts.")
    print(f"Fixture record written to {RESULT_PATH}.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValidationSeedError as error:
        print(f"Validation fixture setup failed: {error}", file=sys.stderr)
        raise SystemExit(2)
