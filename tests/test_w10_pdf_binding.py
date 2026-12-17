"""Check W10's PDF byte binding without executing the didactic gates."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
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


class TestW10AdversarialTrustRoots(unittest.TestCase):
    ROLES = w10.REQUIRED_ADVERSARIAL_ROLES

    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory(prefix="argesim-w10-trust-")
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.root = self.scratch / "candidate"
        self.docs = self.root / "docs"
        self.docs.mkdir(parents=True)
        self.state_dir = self.scratch / "state"
        (self.state_dir / "findings").mkdir(parents=True)
        (self.state_dir / "reviews").mkdir(parents=True)
        self.keys_dir = self.scratch / "ephemeral_keys"
        self.keys_dir.mkdir()
        self.candidate_sha = "b" * 40

        self.outputs: dict[str, str] = {}
        for name in w10.REQUIRED_BUCHSTAND_OUTPUTS:
            path = self.docs / name
            if name in PDF_NAMES:
                _write_minimal_pdf(path, page_count=1, tag=name)
            else:
                path.write_text(f"Fixture artifact: {name}\n", encoding="ascii")
            self.outputs[name] = w10.common.sha256_file(path)
        self.manifest_path = self.docs / "ARGESIM_Buchstand.json"
        w10.common.write_json_ascii(self.manifest_path, {"outputs_sha256": self.outputs})
        self.manifest_sha = w10.common.sha256_file(self.manifest_path)

        gates_dir = self.root / w10.common.GRAND_REVISION_REL / "gates"
        self.gate_digests: dict[str, str] = {}
        for gate in w10.REQUIRED_GATES_1_TO_5:
            gpath = gates_dir / f"{gate}_report.json"
            report = {"git_commit": self.candidate_sha, "gate": gate, "exit_code": 0, "status": "PASS"}
            if gate == "publication":
                # The pre-receipt report at f5a546d verified the published solver study.
                report["steps"] = [
                    {
                        "name": "verify_published_pdf_docker",
                        "command": [
                            "/usr/bin/docker", "run", "--rm", "-v", "/checkout:/work:ro",
                            "argesim-book-toolchain:trixie", "python3",
                            "scripts/build_studienbuch.py", "--verify-pdf",
                        ],
                        "exit_code": 0,
                        "status": "PASS",
                        "stdout_tail": "",
                    },
                    {
                        "name": "pdf_visual_text_check_ARGESIM_SOLVER_STUDY",
                        "command": [
                            "/usr/bin/python3", "scripts/render_pdf_pages.py",
                            "/checkout/docs/ARGESIM_SOLVER_STUDY.pdf", "--pages", "1-5", "--dpi", "72",
                            "--require-german-umlauts", "--docker-pymupdf",
                        ],
                        "exit_code": 0,
                        "status": "PASS",
                        "stdout_tail": "PDF render/check PASS: 5 page(s), 0 blank, 0 edge-clipped, NFC clean.\n",
                    },
                ]
            w10.common.write_json_ascii(gpath, report)
            self.gate_digests[f"gates_1_to_5_{gate}"] = w10.common.sha256_file(gpath)
        self.full_zip_path = self.scratch / "ARGESIM_Full_Rechenlabor.zip"
        self.full_zip_path.write_text("Fixture full offline archive\n", encoding="ascii")
        self.full_zip_sha = w10.common.sha256_file(self.full_zip_path)
        self.m14_report_path = self.scratch / "m14_offline_acceptance.json"
        m14_gates = {
            f"A{idx:02d}": {"status": "PASS"} for idx in range(1, 12)
        }
        m14_gates["A08"] = {
            "status": "PASS",
            "evidence": {
                "variants": {
                    "core": {"sha256": self.outputs["ARGESIM_Bachelor_Rechenlabor.zip"]},
                    "full": {"sha256": self.full_zip_sha},
                }
            },
        }
        w10.common.write_json_ascii(
            self.m14_report_path,
            {
                "schema_version": 1,
                "commit": self.candidate_sha,
                "status": "PASS",
                "gates": m14_gates,
            },
        )
        self.m14_report_sha = w10.common.sha256_file(self.m14_report_path)
        self.external_sha256 = {
            "m14_offline_acceptance.json": self.m14_report_sha,
            "ARGESIM_Full_Rechenlabor.zip": self.full_zip_sha,
            **self.gate_digests,
        }
        w10.common.write_json_ascii(
            self.state_dir / "findings" / "findings_db_v11.json",
            {"findings": []},
        )

        self.priv_keys: dict[str, Path] = {}
        self.key_ids: dict[str, str] = {}
        self.trust_keys: dict[str, dict[str, Any]] = {}
        for role in self.ROLES:
            priv_path = self.keys_dir / f"{role}.priv.pem"
            pub_path = self.keys_dir / f"{role}.pub.pem"
            subprocess.run(
                ["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(priv_path)],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["openssl", "pkey", "-in", str(priv_path), "-pubout", "-out", str(pub_path)],
                check=True,
                capture_output=True,
            )
            key_id = f"key-{role}-v1"
            self.priv_keys[role] = priv_path
            self.key_ids[role] = key_id
            self.trust_keys[key_id] = {
                "role": role,
                "reviewer_id": f"reviewer-{role}",
                "algorithm": "ed25519",
                "public_key_pem": pub_path.read_text(encoding="ascii"),
            }

        self.trust_roots_path = self.scratch / "trust_roots.json"
        w10.common.write_json_ascii(
            self.trust_roots_path,
            {"schema_version": "1.0", "keys": self.trust_keys},
        )
        self._write_signed_reviews()

    def _sign_payload(self, role: str, payload: dict[str, Any], *, priv_role: str | None = None, key_id: str | None = None) -> dict[str, Any]:
        canonical = json.dumps(
            {
                "commit_sha": payload["commit_sha"],
                "evidence_sha256": payload["evidence_sha256"],
                "external_acceptance_sha256": payload["external_acceptance_sha256"],
                "reviewer_id": payload["reviewer_id"],
                "reviewer_role": payload["reviewer_role"],
                "verdict": payload["verdict"],
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("ascii")
        msg_path = self.keys_dir / f"msg_{role}.json"
        sig_path = self.keys_dir / f"msg_{role}.sig"
        msg_path.write_bytes(canonical)
        subprocess.run(
            [
                "openssl",
                "pkeyutl",
                "-sign",
                "-inkey",
                str(self.priv_keys[priv_role or role]),
                "-rawin",
                "-in",
                str(msg_path),
                "-out",
                str(sig_path),
            ],
            check=True,
            capture_output=True,
        )
        sig_b64 = base64.b64encode(sig_path.read_bytes()).decode("ascii")
        signed = dict(payload)
        signed["signature"] = {
            "algorithm": "ed25519",
            "key_id": key_id or self.key_ids[role],
            "signature_b64": sig_b64,
        }
        return signed

    def _write_signed_reviews(self) -> None:
        for role in self.ROLES:
            payload = {
                "reviewer_id": f"reviewer-{role}",
                "reviewer_role": role,
                "commit_sha": self.candidate_sha,
                "verdict": "PASS",
                "evidence_sha256": {"docs/ARGESIM_Buchstand.json": self.manifest_sha},
                "external_acceptance_sha256": dict(self.external_sha256),
            }
            w10.common.write_json_ascii(
                self.state_dir / "reviews" / f"{role}.json",
                self._sign_payload(role, payload),
            )

    def _passing_didactic_report(self) -> dict[str, Any]:
        matrix = {
            "editions": {
                edition: {"pdf_sha256": self.outputs[Path(rel_pdf).name]}
                for edition, rel_pdf in w10.w08_pdf_page_audit.VOLUME_PDFS
            },
            "render_provenance": "verified",
            "renderer": "pdftoppm",
            "renderer_version": "26.07.0",
            "render_dpi": 96,
            "coverage_pct": 100.0,
            "matrix_path": str(self.state_dir / "coverage" / "w08_page_coverage_matrix.json"),
        }
        return {
            "overall_status": "PASS",
            "gates": {
                "G-DID-08": {
                    "status": "PASS",
                    "checks": {"w08_coverage_matrix": matrix},
                }
            },
        }

    def _run_fixture(
        self,
        trust_roots: Path | None = None,
        *,
        env: dict[str, str] | None = None,
        m14_report: Path | None = None,
        full_zip: Path | None = None,
        omit_external_args: bool = False,
    ) -> dict[str, Any]:
        env_patch = {} if env is None else env
        with (
            mock.patch.dict(os.environ, env_patch, clear=False),
            mock.patch.object(w10.common, "check_admission", return_value={"admitted": True}),
            mock.patch.object(w10.common, "git_rev_parse", return_value=self.candidate_sha),
            mock.patch.object(
                w10.run_didactic_gates,
                "evaluate_all_gates",
                return_value=self._passing_didactic_report(),
            ),
        ):
            if env is None:
                os.environ.pop("ARGESIM_RELEASE_TRUST_ROOTS", None)
            return w10.run_w10(
                root=self.root,
                state_dir=self.state_dir,
                pdf_dir=self.docs,
                trust_roots=trust_roots,
                m14_report=None if omit_external_args else (m14_report or self.m14_report_path),
                full_zip=None if omit_external_args else (full_zip or self.full_zip_path),
                dry_run=False,
            )

    def test_valid_four_role_signed_pass_with_trust_roots(self) -> None:
        verdict = self._run_fixture(trust_roots=self.trust_roots_path)
        signoffs = verdict["adversarial_signoffs"]
        self.assertEqual(signoffs["signature_status"], "verified")
        self.assertTrue(signoffs["ok"])
        self.assertEqual(signoffs["errors"], [])
        self.assertEqual(signoffs["verified_key_ids"], self.key_ids)
        self.assertEqual(
            signoffs["trust_roots_sha256"],
            w10.common.sha256_file(self.trust_roots_path),
        )
        self.assertEqual(verdict["release_verdict"], "PASS")

        # Environment fallback ARGESIM_RELEASE_TRUST_ROOTS works when trust_roots is omitted.
        env_verdict = self._run_fixture(
            trust_roots=None,
            env={"ARGESIM_RELEASE_TRUST_ROOTS": str(self.trust_roots_path)},
        )
        self.assertEqual(env_verdict["adversarial_signoffs"]["signature_status"], "verified")
        self.assertEqual(env_verdict["release_verdict"], "PASS")

        # CLI --trust-roots returns exit code 0 and PASS.
        out_path = self.scratch / "cli_verdict.json"
        with (
            mock.patch.object(w10.common, "check_admission", return_value={"admitted": True}),
            mock.patch.object(w10.common, "git_rev_parse", return_value=self.candidate_sha),
            mock.patch.object(
                w10.run_didactic_gates,
                "evaluate_all_gates",
                return_value=self._passing_didactic_report(),
            ),
        ):
            rc = w10.main(
                [
                    "--root", str(self.root),
                    "--state-dir", str(self.state_dir),
                    "--pdf-dir", str(self.docs),
                    "--trust-roots", str(self.trust_roots_path),
                    "--m14-report", str(self.m14_report_path),
                    "--full-zip", str(self.full_zip_path),
                    "--execute",
                    "--output", str(out_path),
                ]
            )
        self.assertEqual(rc, 0)
        cli_payload = json.loads(out_path.read_text(encoding="ascii"))
        self.assertEqual(cli_payload["adversarial_signoffs"]["signature_status"], "verified")
        self.assertEqual(cli_payload["release_verdict"], "PASS")

    def test_tampered_evidence_sha256_fails_verification(self) -> None:
        # Case 1: evidence_sha256 modified to invalid hash without re-signing.
        critic_path = self.state_dir / "reviews" / "critic.json"
        data = json.loads(critic_path.read_text(encoding="ascii"))
        data["evidence_sha256"]["docs/ARGESIM_Buchstand.json"] = "0" * 64
        w10.common.write_json_ascii(critic_path, data)

        verdict = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(verdict["adversarial_signoffs"]["signature_status"], "verification_failed")
        self.assertFalse(verdict["adversarial_signoffs"]["ok"])
        self.assertEqual(verdict["release_verdict"], "FAIL")

        # Case 2: evidence_sha256 adds another valid file digest without re-signing.
        self._write_signed_reviews()
        data = json.loads(critic_path.read_text(encoding="ascii"))
        extra_name = w10.REQUIRED_BUCHSTAND_OUTPUTS[0]
        data["evidence_sha256"][f"docs/{extra_name}"] = self.outputs[extra_name]
        w10.common.write_json_ascii(critic_path, data)

        verdict2 = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(verdict2["adversarial_signoffs"]["signature_status"], "verification_failed")
        self.assertFalse(verdict2["adversarial_signoffs"]["ok"])
        self.assertEqual(verdict2["release_verdict"], "FAIL")

    def test_missing_signature_or_wrong_role_key_fails_verification(self) -> None:
        # Missing signature on one role
        auditor_path = self.state_dir / "reviews" / "auditor.json"
        data = json.loads(auditor_path.read_text(encoding="ascii"))
        del data["signature"]
        w10.common.write_json_ascii(auditor_path, data)

        verdict_missing_sig = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(
            verdict_missing_sig["adversarial_signoffs"]["signature_status"],
            "verification_failed",
        )
        self.assertEqual(verdict_missing_sig["release_verdict"], "FAIL")

        # Role signed with another role's key_id + private key
        self._write_signed_reviews()
        challenger_path = self.state_dir / "reviews" / "challenger.json"
        cdata = json.loads(challenger_path.read_text(encoding="ascii"))
        resigned_wrong_key = self._sign_payload(
            "challenger",
            {k: v for k, v in cdata.items() if k != "signature"},
            priv_role="critic",
            key_id=self.key_ids["critic"],
        )
        w10.common.write_json_ascii(challenger_path, resigned_wrong_key)

        verdict_wrong_role = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(
            verdict_wrong_role["adversarial_signoffs"]["signature_status"],
            "verification_failed",
        )
        self.assertEqual(verdict_wrong_role["release_verdict"], "FAIL")

        # Role claims own key_id but signed by another role's private key
        self._write_signed_reviews()
        resigned_mismatched_sig = self._sign_payload(
            "challenger",
            {k: v for k, v in cdata.items() if k != "signature"},
            priv_role="critic",
            key_id=self.key_ids["challenger"],
        )
        w10.common.write_json_ascii(challenger_path, resigned_mismatched_sig)

        verdict_bad_sig = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(
            verdict_bad_sig["adversarial_signoffs"]["signature_status"],
            "verification_failed",
        )
        self.assertEqual(verdict_bad_sig["release_verdict"], "FAIL")

        # Missing trust roots path fails verification
        self._write_signed_reviews()
        verdict_missing_roots = self._run_fixture(
            trust_roots=self.scratch / "nonexistent_trust_roots.json"
        )
        self.assertEqual(
            verdict_missing_roots["adversarial_signoffs"]["signature_status"],
            "verification_failed",
        )
        self.assertEqual(verdict_missing_roots["release_verdict"], "FAIL")

    def test_omitted_trust_roots_fails_closed_as_missing_configuration(self) -> None:
        verdict = self._run_fixture(trust_roots=None)
        signoffs = verdict["adversarial_signoffs"]
        self.assertEqual(signoffs["signature_status"], "trust_configuration_missing")
        self.assertFalse(signoffs["ok"])
        self.assertEqual(verdict["release_verdict"], "FAIL")

    def _generate_pub_pem(self, *genpkey_args: str, name: str) -> str:
        priv = self.keys_dir / f"{name}.priv.pem"
        pub = self.keys_dir / f"{name}.pub.pem"
        subprocess.run(
            ["openssl", "genpkey", *genpkey_args, "-out", str(priv)],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["openssl", "pkey", "-in", str(priv), "-pubout", "-out", str(pub)],
            check=True,
            capture_output=True,
        )
        return pub.read_text(encoding="ascii")

    def test_non_ed25519_pem_and_algorithm_confusion_rejected(self) -> None:
        # 1. RSA-2048 and Ed448 SPKI PEMs declared as algorithm='ed25519' in trust_roots.
        rsa_pub = self._generate_pub_pem(
            "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", name="rsa2048"
        )
        ed448_pub = self._generate_pub_pem("-algorithm", "ED448", name="ed448")
        for label, bad_pem in (("rsa2048", rsa_pub), ("ed448", ed448_pub)):
            with self.subTest(key_type=label):
                bad_keys = {k: dict(v) for k, v in self.trust_keys.items()}
                bad_keys[self.key_ids["critic"]]["public_key_pem"] = bad_pem
                bad_roots = self.scratch / f"trust_roots_{label}.json"
                w10.common.write_json_ascii(
                    bad_roots, {"schema_version": "1.0", "keys": bad_keys}
                )
                verdict = self._run_fixture(trust_roots=bad_roots)
                signoffs = verdict["adversarial_signoffs"]
                self.assertEqual(signoffs["signature_status"], "verification_failed")
                self.assertFalse(signoffs["ok"])
                self.assertTrue(
                    any("RFC 8410 Ed25519" in err for err in signoffs["errors"]),
                    signoffs["errors"],
                )
                self.assertEqual(verdict["release_verdict"], "FAIL")

        # 2. Wrong signature.algorithm on a role verdict.
        for bad_alg in ("ed448", "rsa-pss", ""):
            with self.subTest(signature_algorithm=bad_alg):
                self._write_signed_reviews()
                critic_path = self.state_dir / "reviews" / "critic.json"
                data = json.loads(critic_path.read_text(encoding="ascii"))
                data["signature"]["algorithm"] = bad_alg
                w10.common.write_json_ascii(critic_path, data)
                verdict = self._run_fixture(trust_roots=self.trust_roots_path)
                self.assertEqual(
                    verdict["adversarial_signoffs"]["signature_status"],
                    "verification_failed",
                )
                self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_invalid_and_multiblock_pem_rejected(self) -> None:
        valid_pem = self.trust_keys[self.key_ids["critic"]]["public_key_pem"].strip()
        priv_pem = self.priv_keys["critic"].read_text(encoding="ascii").strip()
        cases = {
            "invalid_base64": (
                "-----BEGIN PUBLIC KEY-----\n"
                "!!!NOT_VALID_BASE64!!!\n"
                "-----END PUBLIC KEY-----\n"
            ),
            "reversed_markers": (
                "-----END PUBLIC KEY-----\n"
                "MCowBQYDK2VwAyEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==\n"
                "-----BEGIN PUBLIC KEY-----\n"
            ),
            "trailing_private_key_block": f"{valid_pem}\n{priv_pem}\n",
            "two_public_key_blocks": f"{valid_pem}\n{valid_pem}\n",
        }
        for label, bad_pem in cases.items():
            with self.subTest(pem_case=label):
                bad_keys = {k: dict(v) for k, v in self.trust_keys.items()}
                bad_keys[self.key_ids["critic"]]["public_key_pem"] = bad_pem
                bad_roots = self.scratch / f"trust_roots_{label}.json"
                w10.common.write_json_ascii(
                    bad_roots, {"schema_version": "1.0", "keys": bad_keys}
                )
                verdict = self._run_fixture(trust_roots=bad_roots)
                signoffs = verdict["adversarial_signoffs"]
                self.assertEqual(signoffs["signature_status"], "verification_failed")
                self.assertFalse(signoffs["ok"])
                self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_wrong_length_and_corrupt_base64_signature_rejected(self) -> None:
        cases = {
            "short_63_bytes": base64.b64encode(b"x" * 63).decode("ascii"),
            "long_65_bytes": base64.b64encode(b"x" * 65).decode("ascii"),
            "empty_bytes": "",
            "corrupt_base64": "not!valid!base64===",
        }
        for label, bad_sig in cases.items():
            with self.subTest(sig_case=label):
                self._write_signed_reviews()
                critic_path = self.state_dir / "reviews" / "critic.json"
                data = json.loads(critic_path.read_text(encoding="ascii"))
                data["signature"]["signature_b64"] = bad_sig
                w10.common.write_json_ascii(critic_path, data)
                verdict = self._run_fixture(trust_roots=self.trust_roots_path)
                signoffs = verdict["adversarial_signoffs"]
                self.assertEqual(signoffs["signature_status"], "verification_failed")
                self.assertFalse(signoffs["ok"])
                self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_payload_tamper_reviewer_mismatch_and_path_traversal_rejected(self) -> None:
        critic_path = self.state_dir / "reviews" / "critic.json"

        # 1. reviewer_id mismatch even when signed with critic's own private key.
        self._write_signed_reviews()
        base = json.loads(critic_path.read_text(encoding="ascii"))
        unsigned = {k: v for k, v in base.items() if k != "signature"}
        unsigned["reviewer_id"] = "impostor-critic"
        w10.common.write_json_ascii(
            critic_path, self._sign_payload("critic", unsigned)
        )
        verdict_rev = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(
            verdict_rev["adversarial_signoffs"]["signature_status"],
            "verification_failed",
        )
        self.assertEqual(verdict_rev["release_verdict"], "FAIL")

        # 2. Tampered commit_sha, verdict, or reviewer_role without re-signing.
        for field, bad_val in (
            ("commit_sha", "c" * 40),
            ("verdict", "FAIL"),
            ("reviewer_role", "auditor"),
        ):
            with self.subTest(tampered_field=field):
                self._write_signed_reviews()
                data = json.loads(critic_path.read_text(encoding="ascii"))
                data[field] = bad_val
                w10.common.write_json_ascii(critic_path, data)
                verdict = self._run_fixture(trust_roots=self.trust_roots_path)
                self.assertEqual(
                    verdict["adversarial_signoffs"]["signature_status"],
                    "verification_failed",
                )
                self.assertEqual(verdict["release_verdict"], "FAIL")

        # 3. evidence_sha256 path traversal outside candidate root (even when signed).
        self._write_signed_reviews()
        outside = self.scratch / "outside.txt"
        outside.write_text("outside candidate\n", encoding="ascii")
        outside_sha = w10.common.sha256_file(outside)
        data = json.loads(critic_path.read_text(encoding="ascii"))
        unsigned = {k: v for k, v in data.items() if k != "signature"}
        unsigned["evidence_sha256"]["../outside.txt"] = outside_sha
        w10.common.write_json_ascii(
            critic_path, self._sign_payload("critic", unsigned)
        )
        verdict_trav = self._run_fixture(trust_roots=self.trust_roots_path)
        signoffs_trav = verdict_trav["adversarial_signoffs"]
        self.assertEqual(signoffs_trav["signature_status"], "verification_failed")
        self.assertFalse(signoffs_trav["ok"])
        self.assertTrue(
            any("candidate root" in err for err in signoffs_trav["errors"]),
            signoffs_trav["errors"],
        )
        self.assertEqual(verdict_trav["release_verdict"], "FAIL")

    def test_shared_ed25519_public_key_across_roles_rejected(self) -> None:
        # Even if auditor.json is validly signed by critic's private key and uses a
        # distinct key_id/reviewer_id, sharing normalized Ed25519 SPKI DER bytes across
        # two roles must fail trust root validation.
        critic_pem = self.trust_keys[self.key_ids["critic"]]["public_key_pem"]
        b64_body = "".join(critic_pem.strip().splitlines()[1:-1])
        reformatted_pem = (
            "-----BEGIN PUBLIC KEY-----\n"
            f"  {b64_body[:20]} \n {b64_body[20:]} \n"
            "-----END PUBLIC KEY-----"
        )
        shared_keys = {k: dict(v) for k, v in self.trust_keys.items()}
        shared_keys[self.key_ids["auditor"]]["public_key_pem"] = reformatted_pem
        shared_roots = self.scratch / "trust_roots_shared_pubkey.json"
        w10.common.write_json_ascii(
            shared_roots, {"schema_version": "1.0", "keys": shared_keys}
        )

        auditor_path = self.state_dir / "reviews" / "auditor.json"
        adata = json.loads(auditor_path.read_text(encoding="ascii"))
        resigned = self._sign_payload(
            "auditor",
            {k: v for k, v in adata.items() if k != "signature"},
            priv_role="critic",
            key_id=self.key_ids["auditor"],
        )
        w10.common.write_json_ascii(auditor_path, resigned)

        verdict = self._run_fixture(trust_roots=shared_roots)
        signoffs = verdict["adversarial_signoffs"]
        self.assertEqual(signoffs["signature_status"], "verification_failed")
        self.assertFalse(signoffs["ok"])
        self.assertTrue(
            any("shared across multiple roles" in err for err in signoffs["errors"]),
            signoffs["errors"],
        )
        self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_shared_reviewer_id_and_key_id_across_roles_rejected(self) -> None:
        # 1. Shared reviewer_id across two roles (even with distinct valid Ed25519 keys).
        shared_keys = {k: dict(v) for k, v in self.trust_keys.items()}
        shared_keys[self.key_ids["auditor"]]["reviewer_id"] = "reviewer-critic"
        shared_rev_roots = self.scratch / "trust_roots_shared_reviewer.json"
        w10.common.write_json_ascii(
            shared_rev_roots, {"schema_version": "1.0", "keys": shared_keys}
        )

        auditor_path = self.state_dir / "reviews" / "auditor.json"
        adata = json.loads(auditor_path.read_text(encoding="ascii"))
        unsigned = {k: v for k, v in adata.items() if k != "signature"}
        unsigned["reviewer_id"] = "reviewer-critic"
        w10.common.write_json_ascii(
            auditor_path,
            self._sign_payload("auditor", unsigned, priv_role="auditor"),
        )

        verdict = self._run_fixture(trust_roots=shared_rev_roots)
        signoffs = verdict["adversarial_signoffs"]
        self.assertEqual(signoffs["signature_status"], "verification_failed")
        self.assertFalse(signoffs["ok"])
        self.assertTrue(
            any("reviewer_id" in err and "shared" in err for err in signoffs["errors"]),
            signoffs["errors"],
        )
        self.assertEqual(verdict["release_verdict"], "FAIL")

        # 2. Shared key_id across two roles via roles mapping is rejected.
        self._write_signed_reviews()
        roles_map = {role: self.key_ids[role] for role in self.ROLES}
        roles_map["auditor"] = self.key_ids["critic"]
        shared_keyid_roots = self.scratch / "trust_roots_shared_keyid.json"
        w10.common.write_json_ascii(
            shared_keyid_roots,
            {"schema_version": "1.0", "keys": self.trust_keys, "roles": roles_map},
        )
        verdict_kid = self._run_fixture(trust_roots=shared_keyid_roots)
        signoffs_kid = verdict_kid["adversarial_signoffs"]
        self.assertEqual(signoffs_kid["signature_status"], "verification_failed")
        self.assertFalse(signoffs_kid["ok"])
        self.assertEqual(verdict_kid["release_verdict"], "FAIL")

    def test_openssl_timeout_and_oserror_fail_cleanly(self) -> None:
        cases = (
            ("timeout", subprocess.TimeoutExpired(cmd=["openssl", "pkeyutl"], timeout=15)),
            ("file_not_found", FileNotFoundError("openssl binary missing")),
            ("oserror", OSError("exec failure")),
        )
        for label, exc in cases:
            with self.subTest(openssl_error=label):
                with mock.patch.object(w10.subprocess, "run", side_effect=exc):
                    verdict = self._run_fixture(trust_roots=self.trust_roots_path)
                signoffs = verdict["adversarial_signoffs"]
                self.assertEqual(signoffs["signature_status"], "verification_failed")
                self.assertFalse(signoffs["ok"])
                self.assertTrue(
                    any("openssl verify failed:" in err for err in signoffs["errors"]),
                    signoffs["errors"],
                )
                self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_openssl_temp_file_io_error_fails_cleanly(self) -> None:
        with mock.patch.object(
            w10.tempfile,
            "TemporaryDirectory",
            side_effect=OSError("temp dir unavailable"),
        ):
            verdict = self._run_fixture(trust_roots=self.trust_roots_path)
        signoffs = verdict["adversarial_signoffs"]
        self.assertEqual(signoffs["signature_status"], "verification_failed")
        self.assertFalse(signoffs["ok"])
        self.assertTrue(
            any("openssl verify failed:" in err for err in signoffs["errors"]),
            signoffs["errors"],
        )
        self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_custom_gates_dir_override_and_fail_closed(self) -> None:
        alt_gates = self.scratch / "external_gates"
        alt_gates.mkdir(parents=True, exist_ok=True)
        for gate_name in w10.REQUIRED_GATES_1_TO_5:
            src = self.root / w10.common.GRAND_REVISION_REL / "gates" / f"{gate_name}_report.json"
            shutil.copy2(src, alt_gates / f"{gate_name}_report.json")
        # Break the in-repo gates dir to prove --gates-dir reads the detached dir.
        shutil.rmtree(self.root / w10.common.GRAND_REVISION_REL / "gates")

        out_path = self.scratch / "cli_gates_dir_verdict.json"
        with (
            mock.patch.object(w10.common, "check_admission", return_value={"admitted": True}),
            mock.patch.object(w10.common, "git_rev_parse", return_value=self.candidate_sha),
            mock.patch.object(
                w10.run_didactic_gates,
                "evaluate_all_gates",
                return_value=self._passing_didactic_report(),
            ),
        ):
            rc = w10.main(
                [
                    "--root", str(self.root),
                    "--state-dir", str(self.state_dir),
                    "--gates-dir", str(alt_gates),
                    "--pdf-dir", str(self.docs),
                    "--trust-roots", str(self.trust_roots_path),
                    "--m14-report", str(self.m14_report_path),
                    "--full-zip", str(self.full_zip_path),
                    "--execute",
                    "--output", str(out_path),
                ]
            )
        self.assertEqual(rc, 0)
        cli_payload = json.loads(out_path.read_text(encoding="ascii"))
        self.assertTrue(cli_payload["gates_1_to_5"]["ok"])
        self.assertEqual(cli_payload["release_verdict"], "PASS")

        # Missing external gates_dir must fail closed.
        missing_verdict = w10.run_w10(
            root=self.root,
            state_dir=self.state_dir,
            gates_dir=self.scratch / "missing_external_gates",
            pdf_dir=self.docs,
            trust_roots=self.trust_roots_path,
            dry_run=True,
        )
        self.assertFalse(missing_verdict["gates_1_to_5"]["ok"])
        self.assertEqual(missing_verdict["release_verdict"], "FAIL")

    def test_signed_external_evidence_binding_rejects_tampering_and_omission(self) -> None:
        # 1. Tampered external M14 report fails binding even with valid signatures
        bad_m14 = self.scratch / "bad_m14.json"
        bad_m14.write_text(self.m14_report_path.read_text(encoding="ascii") + "\n", encoding="ascii")
        v_m14 = self._run_fixture(trust_roots=self.trust_roots_path, m14_report=bad_m14)
        self.assertFalse(v_m14["external_evidence_binding"]["ok"])
        self.assertEqual(v_m14["release_verdict"], "FAIL")

        # 2. Tampered Full offline ZIP fails binding
        bad_full = self.scratch / "bad_full.zip"
        bad_full.write_text("tampered full zip\n", encoding="ascii")
        v_full = self._run_fixture(trust_roots=self.trust_roots_path, full_zip=bad_full)
        self.assertFalse(v_full["external_evidence_binding"]["ok"])
        self.assertEqual(v_full["release_verdict"], "FAIL")

        # 3. Tampered detached gate report fails binding
        fast_path = self.root / w10.common.GRAND_REVISION_REL / "gates" / "fast_report.json"
        orig_fast = fast_path.read_text(encoding="ascii")
        try:
            fast_path.write_text(orig_fast + "\n", encoding="ascii")
            v_gate = self._run_fixture(trust_roots=self.trust_roots_path)
            self.assertFalse(v_gate["external_evidence_binding"]["ok"])
            self.assertEqual(v_gate["release_verdict"], "FAIL")
        finally:
            fast_path.write_text(orig_fast, encoding="ascii")

        # 4. Omitting --m14-report / --full-zip on --execute fails closed
        v_omit = self._run_fixture(trust_roots=self.trust_roots_path, omit_external_args=True)
        self.assertFalse(v_omit["external_evidence_binding"]["ok"])
        self.assertEqual(v_omit["release_verdict"], "FAIL")

        # 5. Legacy signoff signed WITHOUT external_acceptance_sha256 in canonical payload fails
        for role in self.ROLES:
            p = self.state_dir / "reviews" / f"{role}.json"
            data = json.loads(p.read_text(encoding="ascii"))
            legacy_canon = json.dumps(
                {
                    "commit_sha": data["commit_sha"],
                    "evidence_sha256": data["evidence_sha256"],
                    "reviewer_id": data["reviewer_id"],
                    "reviewer_role": data["reviewer_role"],
                    "verdict": data["verdict"],
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
            ).encode("ascii")
            msg_p = self.keys_dir / f"legacy_{role}.json"
            sig_p = self.keys_dir / f"legacy_{role}.sig"
            msg_p.write_bytes(legacy_canon)
            subprocess.run(
                [
                    "openssl", "pkeyutl", "-sign",
                    "-inkey", str(self.priv_keys[role]),
                    "-rawin", "-in", str(msg_p), "-out", str(sig_p),
                ],
                check=True, capture_output=True,
            )
            data["signature"]["signature_b64"] = base64.b64encode(sig_p.read_bytes()).decode("ascii")
            w10.common.write_json_ascii(p, data)
        v_legacy = self._run_fixture(trust_roots=self.trust_roots_path)
        self.assertEqual(v_legacy["adversarial_signoffs"]["signature_status"], "verification_failed")
        self.assertFalse(v_legacy["adversarial_signoffs"]["ok"])
        self.assertEqual(v_legacy["release_verdict"], "FAIL")

        # 6. Distinct non-ancestor M14 archive_source_commit vs release_candidate_commit fails closed
        self._write_signed_reviews()
        diff_m14 = json.loads(self.m14_report_path.read_text(encoding="ascii"))
        diff_m14["commit"] = "c" * 40
        diff_m14_path = self.scratch / "diff_commit_m14.json"
        w10.common.write_json_ascii(diff_m14_path, diff_m14)
        diff_sha = w10.common.sha256_file(diff_m14_path)
        for role in self.ROLES:
            p = self.state_dir / "reviews" / f"{role}.json"
            data = json.loads(p.read_text(encoding="ascii"))
            data["external_acceptance_sha256"]["m14_offline_acceptance.json"] = diff_sha
            w10.common.write_json_ascii(p, self._sign_payload(role, data))
        with mock.patch.object(w10.common, "git_is_ancestor", return_value=False):
            v_anc = self._run_fixture(trust_roots=self.trust_roots_path, m14_report=diff_m14_path)
        self.assertFalse(v_anc["external_evidence_binding"]["ok"])
        self.assertEqual(v_anc["external_evidence_binding"]["archive_source_commit"], "c" * 40)
        self.assertEqual(v_anc["external_evidence_binding"]["release_candidate_commit"], self.candidate_sha)
        self.assertEqual(v_anc["release_verdict"], "FAIL")
