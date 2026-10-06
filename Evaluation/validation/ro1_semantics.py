#!/usr/bin/env python3
"""Write the pre-registered RO1 formal-semantics interpretation table."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import sha256_file
from validation.common.ro1 import HAS_QUALITY, PARTICIPANT_IN


OUTPUT = PACKAGE_ROOT / "outputs" / "ro1" / "semantics.csv"


ROWS = [
    {
        "construct": "quality restriction",
        "encoding": f"C rdfs:subClassOf [ owl:onProperty <{HAS_QUALITY}> ; owl:someValuesFrom Q ]",
        "formal_owl_meaning": "Every instance of C has at least one hasQuality successor that is an instance of Q.",
        "arrowmapper_interpretation": "Q is included in the administrator-defined permitted quality set offered and accepted for C.",
        "evaluation_claim": "The selected C/Q pair is preserved exactly through generation and retrieval.",
        "boundary": "OWL existential semantics does not state that Q is the only permitted quality.",
        "alternatives": "A SHACL closed shape (sh:closed) or an OWL universal restriction would express the permitted-set reading directly; ArrowMapper keeps the existential form because it is what PCA RDL itself uses for class-quality applicability.",
    },
    {
        "construct": "activity restriction",
        "encoding": f"C rdfs:subClassOf [ owl:onProperty <{PARTICIPANT_IN}> ; owl:someValuesFrom A ]",
        "formal_owl_meaning": "Every instance of C participates in at least one activity that is an instance of A.",
        "arrowmapper_interpretation": "A is included in the administrator-defined permitted activity set offered and accepted for C.",
        "evaluation_claim": "The selected C/A pair is preserved exactly through generation and retrieval.",
        "boundary": "OWL existential semantics does not state that A is the only permitted activity.",
        "alternatives": "A qualified cardinality restriction would additionally bound how many activities of a kind an instance participates in; participantIn with someValuesFrom was chosen because the builder records applicability, not counts.",
    },
    {
        "construct": "multiple restrictions",
        "encoding": "C rdfs:subClassOf R1, R2, ...",
        "formal_owl_meaning": "All subclass restrictions apply conjunctively to instances of C.",
        "arrowmapper_interpretation": "Each selected filler is an independently permitted mapping option.",
        "evaluation_claim": "No selected restriction is lost and no unselected restriction is introduced.",
        "boundary": "The application applies a closed-world permitted-set policy that is stronger than OWL's open-world meaning.",
        "alternatives": "Integrity-constraint semantics (Tao et al., 2010) or SHACL node shapes would make the closed-world reading explicit and checkable; the cost is a second formalism alongside OWL.",
    },
    {
        "construct": "restriction module",
        "encoding": "Turtle graph without an owl:Ontology declaration",
        "formal_owl_meaning": "The RDF triples remain OWL axioms when parsed or merged into an ontology closure.",
        "arrowmapper_interpretation": "The generated file is a reviewable and uploadable custom-mapping module.",
        "evaluation_claim": "The module is parseable, graph-isomorphic after conversion, and confined to a custom named graph.",
        "boundary": "Packaging recommendations such as an ontology declaration are reported diagnostically and do not alter restriction fidelity.",
        "alternatives": "An OTTR template library would name the pattern once and instantiate it per class, giving a reusable, versionable macro instead of a generator that emits triples directly.",
    },
]


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(ROWS[0])
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(ROWS)
    checksum = OUTPUT.with_suffix(".csv.sha256")
    checksum.write_text(f"{sha256_file(OUTPUT)}  {OUTPUT.name}\n", encoding="utf-8")
    print(f"RO1 semantics table written to {OUTPUT}")
    return 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro1_semantics", main))
