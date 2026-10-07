#!/usr/bin/env python3
"""Safely clear generated evidence for one selected research objective."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
OUTPUTS_ROOT = PACKAGE_ROOT / "outputs"
RO_PATTERN = re.compile(r"ro[1-5]|supporting", re.IGNORECASE)
KEEP_NAMES = {".gitkeep", ".gitignore"}

# What each implemented study script writes under its RO's output root
# (outputs/<ro>/...). Used by --only to clear just the scripts about to be
# re-run when resuming a partial run from a specific step, instead of wiping
# the whole RO. Kept as a hardcoded map rather than importing each script to
# introspect a self-declared constant, since importing would pull in each
# script's full dependency chain (Playwright, rdflib, ROBOT helpers) just to
# read a list of paths.
SCRIPT_OUTPUTS: dict[str, tuple[str, ...]] = {
    "ro1_builder_workflow.py": (
        "case_manifest.json",
        "builder_workflow.json",
        "selection_fidelity.json",
        "artifacts/generated",
        "artifacts/boundary",
        "artifacts/browser",
    ),
    "ro1_competency_questions.py": ("competency_questions.json",),
    "ro1_all_class_roundtrip.py": ("all_class_roundtrip.json",),
    "ro1_external_tool_checks.py": (
        "external_tools.json",
        "mutation_coverage.csv",
        "artifacts/external_tools",
    ),
    "ro1_template_oracle.py": ("template_oracle.json", "artifacts/template_oracle"),
    "ro1_conformance_reasoning.py": ("conformance_reasoning.json",),
    "ro1_semantics.py": ("semantics.csv",),
    "ro2_selection_correctness.py": ("selection_correctness.json", "artifacts"),
    "ro2_unit_entailment.py": ("unit_entailment.json",),
    "ro2_walkthrough_repeated.py": ("walkthrough_runs.csv",),
    "ro2_klm_model.py": ("klm_model.csv", "cost_summary.json"),
    "ro3_validation_effectiveness.py": (
        "fault_catalogue.json",
        "observations.csv",
        "coverage_matrix.csv",
        "metrics.json",
        "artifacts/manifests",
        "artifacts/conditions",
    ),
    "ro3_metamorphic_relations.py": ("metamorphic.json",),
    "ro3_layer_ablation.py": ("ablation.csv", "layer_ablation.json"),
    "ro3_shacl_differential.py": ("shacl_agreement.csv", "shacl_differential.json", "artifacts/shapes.ttl"),
    "ro3_iri_differential.py": ("iri_differential.json",),
    "ro4_state_machine.py": ("state_machine_runs.json", "artifacts/steps"),
    "ro4_invariants.py": ("invariants.csv", "invariant_checks.json"),
    "ro4_validation_gate.py": ("validation_gate.json",),
    "ro4_transaction_failure.py": ("transaction_failures.json",),
    # One invocation per backend worker configuration. Each writes its own
    # partial result and rewrites concurrent_saves.json from whichever partials
    # exist, so a run that reached only one configuration reads as incomplete.
    "ro4_concurrent_save.py": (
        "concurrent_saves.json",
        "artifacts/concurrent_single.json",
        "artifacts/concurrent_multi.json",
    ),
    "ro5_comparison_metamorphic.py": (
        "comparison_metamorphic.json", "observations.csv", "artifacts/fixtures",
    ),
    "ro5_export_contract.py": ("export_contract.json", "artifacts/exports"),
    "ro5_export_privacy.py": ("export_privacy.json",),
    "ro5_independent_consumer.py": ("independent_consumer.json",),
    # outputs/supporting/ is shared with the traceability matrix, the fixture
    # record and the toolchain record, none of which a supporting study owns, so
    # this objective is only ever cleared file by file, never wholesale.
    "supporting_tenant_isolation.py": ("tenant_isolation.json", "observations.csv"),
    "supporting_single_command_deployment.py": ("single_command_deployment.json",),
}

# Cross-script read dependencies. A resume that skips a producer script without
# its output already present on disk must fail loudly rather than silently
# degrade: ro1_conformance_reasoning.py, for example, does not error when
# external_tools.json is missing -- it quietly records verdict "pending"
# instead (see its EXTERNAL_EVIDENCE handling), which would otherwise look
# like a plausible result rather than an operator mistake.
SCRIPT_REQUIRES: dict[str, tuple[str, ...]] = {
    "ro1_competency_questions.py": ("case_manifest.json", "artifacts/generated"),
    "ro1_all_class_roundtrip.py": ("case_manifest.json", "artifacts/generated"),
    "ro1_external_tool_checks.py": ("case_manifest.json", "artifacts/generated"),
    "ro1_template_oracle.py": ("case_manifest.json", "artifacts/generated"),
    "ro1_conformance_reasoning.py": (
        "case_manifest.json",
        "artifacts/generated",
        "external_tools.json",
    ),
    "ro2_walkthrough_repeated.py": ("artifacts",),
    "ro2_klm_model.py": ("walkthrough_runs.csv",),
    "ro3_metamorphic_relations.py": ("observations.csv", "artifacts/conditions"),
    "ro3_layer_ablation.py": ("observations.csv", "metrics.json"),
    "ro3_shacl_differential.py": ("observations.csv", "artifacts/conditions"),
    "ro4_invariants.py": ("state_machine_runs.json", "artifacts/steps"),
    "ro5_export_contract.py": ("artifacts/fixtures",),
    "ro5_independent_consumer.py": ("artifacts/exports",),
    # The privacy study folds the custom-row relation (EX6) of the contract study into its own verdict.
    "ro5_export_privacy.py": ("artifacts/exports", "export_contract.json"),
}


def missing_prerequisites(
    names: list[str], *, ro: str, outputs_root: Path = OUTPUTS_ROOT
) -> list[str]:
    """Relative paths ``names`` need but that won't exist once their own
    scripts' output is cleared -- neither already on disk outside what's about
    to be cleared, nor about to be regenerated by one of ``names`` itself."""
    target_root = (outputs_root / ro.lower()).resolve()
    only_paths = {path for name in names for path in SCRIPT_OUTPUTS.get(name, ())}
    required = {path for name in names for path in SCRIPT_REQUIRES.get(name, ())}
    return sorted(
        path
        for path in required
        if path not in only_paths and not (target_root / path).exists()
    )


def verify_steps(names: list[str], *, ro: str, outputs_root: Path = OUTPUTS_ROOT) -> list[str]:
    """Problems with the evidence the named scripts already wrote, empty when it can be reused.

    A resumed run reuses these steps as they are, so each evidence file must exist,
    match its checksum sidecar, and not report a verdict of pending or not_supported.
    Directories of artefacts (a path with no suffix) are not inspected: the scripts
    that read them have their own prerequisite check.
    """
    target = (outputs_root / ro.lower()).resolve()
    problems: list[str] = []
    for name in names:
        for relative in SCRIPT_OUTPUTS[name]:
            path = target / relative
            if not Path(relative).suffix:
                continue
            if not path.is_file():
                problems.append(f"{name}: {relative} is missing")
                continue
            sidecar = path.with_name(path.name + ".sha256")
            if sidecar.is_file():
                recorded = sidecar.read_text(encoding="utf-8").split()[0]
                if hashlib.sha256(path.read_bytes()).hexdigest() != recorded:
                    problems.append(f"{name}: {relative} does not match its checksum")
            if path.suffix == ".json":
                try:
                    verdict = json.loads(path.read_text(encoding="utf-8")).get("verdict")
                except (ValueError, AttributeError):
                    problems.append(f"{name}: {relative} is not readable JSON")
                    continue
                if verdict in {"pending", "not_supported"}:
                    problems.append(f"{name}: {relative} reports {verdict}")
    return problems


def clear_ro_output(
    selector: str, *, outputs_root: Path = OUTPUTS_ROOT, only: set[str] | None = None
) -> tuple[Path, int]:
    if not RO_PATTERN.fullmatch(selector):
        raise ValueError(f"invalid RO selector: {selector}")
    normalized = selector.lower()
    root = outputs_root.resolve()
    target = (root / normalized).resolve()
    if target.parent != root or target.name != normalized:
        raise RuntimeError(f"refusing unsafe RO output path: {target}")

    target.mkdir(parents=True, exist_ok=True)

    def clear(directory: Path) -> int:
        """Remove generated entries below ``directory`` but keep the layout files.

        ``.gitkeep`` and ``.gitignore`` describe how the output tree is versioned,
        not what a run produced. Deleting them would make every run rewrite the
        repository layout and lose the rule that keeps 2,340 generated modules
        out of version control.
        """
        count = 0
        for child in directory.iterdir():
            if child.name in KEEP_NAMES:
                continue
            if child.is_symlink() or child.is_file():
                child.unlink()
                count += 1
            elif child.is_dir():
                if child.resolve().parent != directory.resolve():
                    raise RuntimeError(f"refusing unsafe nested output path: {child}")
                count += clear(child)
                if not any(child.iterdir()):
                    child.rmdir()
            else:
                raise RuntimeError(f"refusing unknown output entry: {child}")
        return count

    if normalized == "supporting" and only is None:
        only = {
            path for name, paths in SCRIPT_OUTPUTS.items()
            if name.startswith("supporting_") for path in paths
        }

    if only is None:
        removed = clear(target)
        return target, removed

    removed = 0
    touched_parents: set[Path] = set()
    for relative in only:
        path = (target / relative).resolve()
        try:
            path.relative_to(target)
        except ValueError as exc:
            raise RuntimeError(f"refusing unsafe RO output path: {path}") from exc
        if path.is_dir():
            removed += clear(path)
            if not any(path.iterdir()):
                path.rmdir()
        elif path.is_file() or path.is_symlink():
            path.unlink()
            removed += 1
            sidecar = path.parent / f"{path.name}.sha256"
            if sidecar.is_file():
                sidecar.unlink()
                removed += 1
        # A full wipe prunes an emptied parent (e.g. "artifacts" once every
        # subdirectory it owns is gone) as part of the same recursive walk;
        # a selective clear processes each owned path independently, so that
        # pruning has to be done explicitly after the fact instead.
        parent = path.parent
        while parent != target:
            touched_parents.add(parent)
            parent = parent.parent

    for parent in sorted(touched_parents, key=lambda candidate: len(candidate.parts), reverse=True):
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()

    return target, removed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("ro", help="RO1, RO2, RO3, RO4, RO5, or supporting")
    parser.add_argument(
        "--only",
        nargs="+",
        metavar="SCRIPT",
        help="only clear the output owned by these scripts (basenames, e.g. "
        "ro1_external_tool_checks.py) instead of the whole RO; used when "
        "resuming a partial run from a specific step",
    )
    parser.add_argument(
        "--verify",
        nargs="+",
        metavar="SCRIPT",
        help="clear nothing: check that the evidence these scripts already wrote exists, "
        "matches its checksum and is not pending or not_supported, so a run resumed after "
        "them can reuse it; exits 1 and lists the problems otherwise",
    )
    args = parser.parse_args()
    if args.verify:
        unknown = sorted(name for name in args.verify if name not in SCRIPT_OUTPUTS)
        if unknown:
            parser.error(f"no registered outputs for {unknown}")
        problems = verify_steps(args.verify, ro=args.ro)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        if problems:
            print(f"Existing {args.ro.upper()} evidence cannot be reused.", file=sys.stderr)
            return 1
        print(f"Existing {args.ro.upper()} evidence is complete for: {', '.join(args.verify)}.")
        return 0
    try:
        if args.only:
            unknown = sorted(name for name in args.only if name not in SCRIPT_OUTPUTS)
            if unknown:
                raise ValueError(
                    f"no registered outputs for {unknown}; add an entry to "
                    f"SCRIPT_OUTPUTS in {Path(__file__).name} naming the evidence "
                    f"files, tables and artefact directories each script owns. "
                    f"Resuming without that would leave the step's previous "
                    f"output on disk, where traceability would read its stale "
                    f"verdict as current."
                )
            missing = missing_prerequisites(args.only, ro=args.ro)
            if missing:
                raise RuntimeError(
                    f"refusing to resume at {sorted(args.only)}: missing prerequisite "
                    f"output {missing} -- run an earlier step first"
                )
            only_paths = {path for name in args.only for path in SCRIPT_OUTPUTS[name]}
            target, removed = clear_ro_output(args.ro, only=only_paths)
        else:
            target, removed = clear_ro_output(args.ro)
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(f"Cleared {removed} stale output entr{'y' if removed == 1 else 'ies'} from {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
