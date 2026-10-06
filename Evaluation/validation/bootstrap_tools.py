#!/usr/bin/env python3
"""Install and verify the pinned local toolchain used by the validation studies."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
CONFIG_PATH = PACKAGE_ROOT / "config" / "tools.yaml"
TOOLS_ROOT = EVALUATION_ROOT / ".tools"
PYTHON_ARTIFACT_ROOT = TOOLS_ROOT / "python-packages"
EVIDENCE_PATH = PACKAGE_ROOT / "outputs" / "supporting" / "toolchain.json"


def run(command: list[str], *, timeout: float = 600.0) -> dict[str, object]:
    process = subprocess.run(
        command, text=True, capture_output=True, timeout=timeout, check=False
    )
    if process.returncode != 0:
        detail = (process.stderr or process.stdout).strip()
        raise RuntimeError(f"{' '.join(command)} failed ({process.returncode}): {detail}")
    return {
        "command": command,
        "exit_code": process.returncode,
        "stdout": process.stdout.strip(),
        "stderr": process.stderr.strip(),
    }


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_pip() -> None:
    """Provision pip in minimal virtual environments (for example, uv venvs)."""
    try:
        importlib.metadata.version("pip")
    except importlib.metadata.PackageNotFoundError:
        run([sys.executable, "-m", "ensurepip", "--upgrade"], timeout=300)


def ensure_python_artifact(name: str, requirement: str, artifact: dict[str, str]) -> Path:
    """Return a locally cached wheel only after checking its registered hash."""
    PYTHON_ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    destination = PYTHON_ARTIFACT_ROOT / artifact["filename"]
    expected_hash = artifact["sha256"].lower()
    if destination.is_file() and file_sha256(destination) == expected_hash:
        return destination.resolve()

    with tempfile.TemporaryDirectory(dir=PYTHON_ARTIFACT_ROOT) as directory:
        run(
            [sys.executable, "-m", "pip", "download", "--no-deps", "--only-binary=:all:",
             "--dest", directory, requirement],
            timeout=900,
        )
        downloaded = Path(directory) / artifact["filename"]
        if not downloaded.is_file():
            raise RuntimeError(
                f"pinned artifact for {name} was not downloaded as {artifact['filename']}"
            )
        actual_hash = file_sha256(downloaded)
        if actual_hash != expected_hash:
            raise RuntimeError(
                f"{name} artifact checksum mismatch: expected {expected_hash}, "
                f"received {actual_hash}"
            )
        downloaded.replace(destination)
    return destination.resolve()


def ensure_packages(
    packages: dict[str, str], artifacts: dict[str, dict[str, str]] | None = None
) -> dict[str, str]:
    artifacts = artifacts or {}
    missing = []
    for name, expected in packages.items():
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual = None
        if actual != expected:
            missing.append(f"{name}=={expected}")
    # An exact version string does not prove that the installed files came from
    # the registered distribution artifact. Artifact-backed packages are always
    # reinstalled, without dependencies, from the hash-verified cached wheel.
    # This gives a pre-provisioned environment the same provenance guarantee as
    # a clean environment and repairs any locally modified package files.
    if missing or artifacts:
        ensure_pip()
        for name, artifact in artifacts.items():
            if name not in packages:
                raise RuntimeError(f"artifact registered for unknown Python package {name}")
            requirement = f"{name}=={packages[name]}"
            wheel = ensure_python_artifact(name, requirement, artifact)
            run(
                [sys.executable, "-m", "pip", "install", "--force-reinstall", "--no-deps", str(wheel)],
                timeout=900,
            )
            if requirement in missing:
                missing.remove(requirement)
        # Packages without a registered distribution artifact retain the
        # project's existing exact-version installation behaviour.
    if missing:
        run([sys.executable, "-m", "pip", "install", *missing], timeout=900)
    return {name: importlib.metadata.version(name) for name in packages}


def ensure_robot(config: dict[str, str]) -> tuple[Path, dict[str, object]]:
    TOOLS_ROOT.mkdir(parents=True, exist_ok=True)
    destination = TOOLS_ROOT / f"robot-{config['version']}.jar"
    expected = config["sha256"].lower()
    if not destination.is_file() or file_sha256(destination) != expected:
        with tempfile.NamedTemporaryFile(dir=TOOLS_ROOT, suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
        try:
            urllib.request.urlretrieve(config["url"], temporary)
            actual = file_sha256(temporary)
            if actual != expected:
                raise RuntimeError(
                    f"ROBOT checksum mismatch: expected {expected}, received {actual}"
                )
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    java = shutil.which("java")
    if java is None:
        raise RuntimeError("Java is required to run the pinned ROBOT/HermiT toolchain")
    version = run([java, "-jar", str(destination), "--version"], timeout=60)
    return destination.resolve(), {
        "path": str(destination.resolve()),
        "sha256": file_sha256(destination),
        "version_check": version,
    }


def ensure_browser(browser: str) -> dict[str, object]:
    install = run([sys.executable, "-m", "playwright", "install", browser], timeout=900)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser_type = getattr(playwright, browser)
        instance = browser_type.launch(headless=True)
        reported_version = instance.version
        instance.close()
    return {"name": browser, "version": reported_version, "install": install}


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    artifact_config = config.get("python_package_artifacts", {})
    packages = ensure_packages(config["python_packages"], artifact_config)
    robot_path, robot = ensure_robot(config["robot"])
    browser = ensure_browser(config["browser"])
    evidence = {
        "schema_version": 1,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": {"executable": sys.executable, "version": sys.version},
        "packages": packages,
        "package_artifacts": {
            name: {
                **artifact,
                "path": str((PYTHON_ARTIFACT_ROOT / artifact["filename"]).resolve()),
                "verified_sha256": file_sha256(PYTHON_ARTIFACT_ROOT / artifact["filename"]),
                "installation": "forced reinstall from verified wheel with --no-deps",
            }
            for name, artifact in artifact_config.items()
        },
        "robot": robot,
        "browser": browser,
        "environment": {
            "ARROWMAPPER_ROBOT_JAR": str(robot_path),
            "ARROWMAPPER_RO1_BROWSER": "1",
            "ARROWMAPPER_RO1_OOPS": "1",
            "ARROWMAPPER_RO3_SHACL_ENGINE": f"pyshacl=={packages['pyshacl']}",
        },
    }
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(str(robot_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
