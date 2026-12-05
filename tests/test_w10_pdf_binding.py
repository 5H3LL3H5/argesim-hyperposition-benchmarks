"""Check W10's PDF byte binding without executing the didactic gates."""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.test_v11_workflows_and_state import _write_minimal_pdf
from tools.review_workflows import w10_final_release_acceptance as w10

PDF_NAMES = (
    "ARGESIM_Band_I_Grundlagen.pdf",
    "ARGESIM_Band_II_Solvertechnik.pdf",
    "ARGESIM_Band_III_Anwendungen.pdf",
    "ARGESIM_SOLVER_STUDY.pdf",
)


class TestW10PdfBinding(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory(prefix="argesim-w10-pdf-binding-")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "candidate"
        self.docs = self.root / "docs"
        self.docs.mkdir(parents=True)
        self.staged = Path(scratch.name) / "staged"
        self.staged.mkdir()
        self.manifest = self.docs / "ARGESIM_Buchstand.json"
        self.outputs = {}
        for name in w10.REQUIRED_BUCHSTAND_OUTPUTS:
            path = self.docs / name
            if name in PDF_NAMES:
                _write_minimal_pdf(path, page_count=1, tag=name)
            else:
                path.write_text(f"Fixture artifact: {name}\n", encoding="ascii")
            self.outputs[name] = w10.common.sha256_file(path)
        for name in PDF_NAMES:
            shutil.copyfile(self.docs / name, self.staged / name)
        w10.common.write_json_ascii(self.manifest, {"outputs_sha256": self.outputs})

    def _fixture_verdict(
        self, pdf_dir: Path | None = None, *, changed_review_digest: bool = False
    ) -> dict[str, Any]:
        matrix = {
            "editions": {
                edition: {"pdf_sha256": self.outputs[Path(rel_pdf).name]}
                for edition, rel_pdf in w10.w08_pdf_page_audit.VOLUME_PDFS
            },
        }
        if changed_review_digest:
            matrix["editions"]["band1"]["pdf_sha256"] = self.outputs[PDF_NAMES[1]]
        report = {"overall_status": "PASS", "gates": {"G-DID-08": {
            "status": "PASS", "checks": {"w08_coverage_matrix": matrix},
        }}}
        with (
            mock.patch.object(w10.common, "check_admission", return_value={"admitted": True}),
            mock.patch.object(w10.common, "git_rev_parse", return_value="a" * 40),
            mock.patch.object(
                w10.run_didactic_gates,
                "evaluate_all_gates",
                return_value=report,
            ) as evaluate_gates,
        ):
            verdict = w10.run_w10(root=self.root, pdf_dir=pdf_dir)
        self.assertEqual(evaluate_gates.call_args.kwargs["pdf_dir"], pdf_dir or self.docs)
        self.assertEqual(
            verdict["adversarial_signoffs"]["signature_status"], "trust_configuration_missing"
        )
        self.assertEqual(verdict["release_verdict"], "FAIL")
        return verdict

    def test_default_and_exact_staged_pdf_copies_bind(self) -> None:
        for pdf_dir in (None, self.staged):
            with self.subTest(pdf_dir=pdf_dir):
                verdict = self._fixture_verdict(pdf_dir)
                self.assertTrue(verdict["buchstand_check"]["ok"])
                self.assertEqual(
                    verdict["g_did_08_pdf_binding"],
                    {
                        "pdf_dir": str(pdf_dir or self.docs),
                        "artifact_sha256": {name: self.outputs[name] for name in PDF_NAMES},
                        "errors": [],
                        "ok": True,
                    },
                )

    def test_missing_staged_pdf_fails_binding(self) -> None:
        name = PDF_NAMES[1]
        (self.staged / name).unlink()
        verdict = self._fixture_verdict(self.staged)
        self.assertTrue(verdict["buchstand_check"]["ok"])
        binding = verdict["g_did_08_pdf_binding"]
        self.assertFalse(binding["ok"])
        self.assertEqual(binding["errors"], [f"{name}: missing or not a regular PDF file"])
        self.assertEqual(
            binding["artifact_sha256"], {pdf: self.outputs[pdf] for pdf in PDF_NAMES if pdf != name}
        )

    def test_stale_staged_pdf_fails_binding(self) -> None:
        name = PDF_NAMES[3]
        older_pdf = self.staged / name
        _write_minimal_pdf(older_pdf, page_count=1, tag="Older fixture edition")
        stale_sha = hashlib.sha256(older_pdf.read_bytes()).hexdigest()
        verdict = self._fixture_verdict(self.staged)
        self.assertTrue(verdict["buchstand_check"]["ok"])
        binding = verdict["g_did_08_pdf_binding"]
        self.assertFalse(binding["ok"])
        expected = {pdf: self.outputs[pdf] for pdf in PDF_NAMES}
        expected[name] = stale_sha
        self.assertEqual(binding["artifact_sha256"], expected)
        self.assertEqual(
            binding["errors"],
            [f"SHA-256 mismatch for {name}: expected {self.outputs[name][:12]}, got {stale_sha[:12]}"],
        )

    def test_invalid_buchstand_cannot_supply_binding_hashes(self) -> None:
        self.outputs[PDF_NAMES[0]] = "0" * 64
        self.manifest.write_text(json.dumps({"outputs_sha256": self.outputs}), encoding="ascii")
        verdict = self._fixture_verdict(self.staged)
        self.assertFalse(verdict["buchstand_check"]["ok"])
        binding = verdict["g_did_08_pdf_binding"]
        self.assertFalse(binding["ok"])
        self.assertEqual(binding["artifact_sha256"], {})
        self.assertEqual(
            binding["errors"], ["Cannot bind G-DID-08 PDFs without a valid docs/ARGESIM_Buchstand.json"]
        )

    def test_gate_digest_must_also_match_bound_files(self) -> None:
        verdict = self._fixture_verdict(self.staged, changed_review_digest=True)
        binding = verdict["g_did_08_pdf_binding"]
        self.assertTrue(verdict["buchstand_check"]["ok"])
        self.assertFalse(binding["ok"])
        self.assertEqual(binding["artifact_sha256"], {name: self.outputs[name] for name in PDF_NAMES})
        self.assertEqual(binding["errors"], [
            f"G-DID-08 did not verify the Buchstand PDF digest for {PDF_NAMES[0]}",
        ])
