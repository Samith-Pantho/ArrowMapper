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
import time
import urllib.request
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
CONFIG_PATH = PACKAGE_ROOT / "config" / "tools.yaml"
TOOLS_ROOT = EVALUATION_ROOT / ".tools"
PYTHON_ARTIFACT_ROOT = TOOLS_ROOT / "python-packages"
EVIDENCE_PATH = PACKAGE_ROOT / "outputs" / "supporting" / "toolchain.json"
LOCK_PATH = TOOLS_ROOT / "bootstrap.lock"
# What the last bootstrap did for each artifact-backed package, recorded in the toolchain evidence.
INSTALL_ACTIONS: dict[str, str] = {}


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


def _try_lock(handle) -> None:
    handle.seek(0)
    if sys.platform == "win32":
        import msvcrt

        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(handle) -> None:
    handle.seek(0)
    if sys.platform == "win32":
        import msvcrt

        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def exclusive_lock(path: Path, timeout: float = 1800.0) -> Iterator[None]:
    """Hold an exclusive lock across processes.

    Two validation runs started at once share one virtual environment. A package
    reinstall removes and rewrites the files the other run is reading or writing,
    so the install step is taken by one process at a time.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a+b")
    try:
        if handle.seek(0, 2) == 0:
            handle.write(b"0")
            handle.flush()
        deadline = time.monotonic() + timeout
        while True:
            try:
                _try_lock(handle)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"another run holds {path}; waited {timeout:.0f} seconds") from None
                time.sleep(0.5)
        try:
            yield
        finally:
            try:
                _unlock(handle)
            except OSError:
                pass
    finally:
        handle.close()


def installed_matches_wheel(name: str, wheel: Path) -> bool:
    """True when every file the verified wheel carries is installed, byte for byte.

    The wheel's own checksum was verified when it was cached, so identical
    installed files carry the same provenance as a fresh install from it. Console
    scripts and other ``.data`` entries are placed outside the package directory
    and are not compared, and the ``.dist-info`` records pip writes at install time
    (``RECORD``, ``INSTALLER``, ``direct_url.json``) differ by design.
    """
    try:
        distribution = importlib.metadata.distribution(name)
        archive = zipfile.ZipFile(wheel)
    except (importlib.metadata.PackageNotFoundError, OSError, zipfile.BadZipFile):
        return False
    with archive:
        for entry in archive.infolist():
            filename = entry.filename
            if entry.is_dir() or ".data/" in filename:
                continue
            if ".dist-info/" in filename and not filename.endswith(".dist-info/METADATA"):
                continue
            installed = Path(str(distribution.locate_file(filename)))
            if not installed.is_file():
                return False
            if hashlib.sha256(archive.read(entry)).hexdigest() != file_sha256(installed):
                return False
    return True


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
    with exclusive_lock(LOCK_PATH):
        return _ensure_packages(packages, artifacts)


def _ensure_packages(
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
    # the registered distribution artifact. Artifact-backed packages are compared
    # file by file with the hash-verified cached wheel, and reinstalled from it,
    # without dependencies, unless every file is identical. A pre-provisioned
    # environment therefore gets the same provenance guarantee as a clean one,
    # and any locally modified package file is repaired.
    if missing or artifacts:
        ensure_pip()
        for name, artifact in artifacts.items():
            if name not in packages:
                raise RuntimeError(f"artifact registered for unknown Python package {name}")
            requirement = f"{name}=={packages[name]}"
            wheel = ensure_python_artifact(name, requirement, artifact)
            if requirement not in missing and installed_matches_wheel(name, wheel):
                INSTALL_ACTIONS[name] = "installed files verified identical to the cached wheel; not reinstalled"
                continue
            run(
                [sys.executable, "-m", "pip", "install", "--force-reinstall", "--no-deps", str(wheel)],
                timeout=900,
            )
            INSTALL_ACTIONS[name] = "reinstalled from the verified wheel with --no-deps"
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
                "installation": INSTALL_ACTIONS.get(
                    name, "reinstalled from the verified wheel with --no-deps when the installed files differed"
                ),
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
