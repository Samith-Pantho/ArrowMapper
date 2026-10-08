"""claims.yaml is judged by content: the pipeline writes verdicts into it, so its timestamp says nothing."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE_ROOT.parent))

from validation import claim_traceability, finalize_outputs

CLAIMS = (
    '{"claims": [\n'
    '  {"id": "C-A", "verdict": "pending", "text": "first"},\n'
    '  {"id": "C-B", "verdict": "pending", "text": "second"}\n'
    ']}\n'
)


class Registered:
    """A folder standing in for config/ with its own claims.yaml and reference file."""

    def __enter__(self) -> "Registered":
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.claims, self.reference = root / "claims.yaml", root / "claims_criteria.sha256"
        self.claims.write_text(CLAIMS, encoding="utf-8", newline="\n")
        self.patches = [
            mock.patch.object(finalize_outputs, "CONFIG_ROOT", root),
            mock.patch.object(finalize_outputs, "CLAIMS_REFERENCE", self.reference),
        ]
        for patch in self.patches:
            patch.start()
        return self

    def __exit__(self, *_: object) -> None:
        for patch in self.patches:
            patch.stop()
        self.folder.cleanup()


class ClaimsCriteriaTests(unittest.TestCase):
    def test_without_a_registered_hash_the_criteria_are_not_confirmed(self) -> None:
        with Registered():
            check = finalize_outputs.claims_criteria_check()
            self.assertIsNone(check["registered_sha256"])
            self.assertFalse(check["criteria_match_registered"])

    def test_verdicts_moving_from_pending_to_supported_keep_the_match(self) -> None:
        with Registered() as registered:
            finalize_outputs.register_claims_criteria()
            check = finalize_outputs.claims_criteria_check()
            self.assertTrue(check["criteria_match_registered"])
            self.assertFalse(check["file_equals_registered"])          # still pending
            claim_traceability.persist_verdicts(registered.claims, {"C-A": "supported"})
            check = finalize_outputs.claims_criteria_check()
            self.assertTrue(check["criteria_match_registered"])
            self.assertFalse(check["file_equals_registered"])          # one claim still pending
            claim_traceability.persist_verdicts(registered.claims, {"C-B": "supported"})
            check = finalize_outputs.claims_criteria_check()
            self.assertTrue(check["criteria_match_registered"])
            self.assertTrue(check["file_equals_registered"])           # every claim supported: the file is the reference

    def test_a_failed_claim_still_matches_but_the_file_does_not_equal_the_reference(self) -> None:
        with Registered() as registered:
            finalize_outputs.register_claims_criteria()
            claim_traceability.persist_verdicts(registered.claims, {"C-A": "supported", "C-B": "not_supported"})
            check = finalize_outputs.claims_criteria_check()
            self.assertTrue(check["criteria_match_registered"])
            self.assertFalse(check["file_equals_registered"])

    def test_an_edit_to_the_criteria_text_is_caught(self) -> None:
        with Registered() as registered:
            finalize_outputs.register_claims_criteria()
            registered.claims.write_text(CLAIMS.replace("second", "edited"), encoding="utf-8", newline="\n")
            self.assertFalse(finalize_outputs.claims_criteria_check()["criteria_match_registered"])

    def test_windows_line_endings_do_not_matter(self) -> None:
        with Registered() as registered:
            finalize_outputs.register_claims_criteria()
            registered.claims.write_bytes(CLAIMS.replace("\n", "\r\n").encode("utf-8"))
            self.assertTrue(finalize_outputs.claims_criteria_check()["criteria_match_registered"])

    def test_the_real_claims_file_has_a_verdict_field_for_every_claim(self) -> None:
        text = (PACKAGE_ROOT / "config" / "claims.yaml").read_text(encoding="utf-8")
        self.assertEqual(text.count('"id": "C-'), text.count('"verdict":'))


if __name__ == "__main__":
    unittest.main()
