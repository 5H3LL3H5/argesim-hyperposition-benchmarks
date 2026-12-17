"""Offline release evidence staging fixture. All evidence bytes are synthetic."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile


HELPER = Path(__file__).resolve().parents[1] / "tools/review_workflows/stage_release_evidence.py"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fake_full_zip():
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("pruefen.py", "# Synthetic lab fixture.\n")
        archive.writestr("rechenlabor/kavitaet_verlauf/src/test_figures.py", "# Fixture.\n")
    return output.getvalue()


@unittest.skipUnless(sys.version_info >= (3, 12), "strict release staging uses Python 3.12 tarfile APIs")
class StageReleaseEvidenceTest(unittest.TestCase):
    def setUp(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.checkout = work / "checkout"
        self.checkout.mkdir()
        self.runner = work / "runner"
        self.runner.mkdir()
        self.bundle = work / "evidence.tar"
        self.destination = self.runner / "argesim-release-evidence"
        self.git("init", "--quiet", "--template=")
        self.git("commit", "--quiet", "--allow-empty", "-m", "Synthetic source")
        self.source_commit = self.git("rev-parse", "HEAD")
        self.manifest = self.checkout / "docs" / "ARGESIM_Buchstand.json"
        self.manifest.parent.mkdir()
        self.manifest.write_bytes(b'{"edition":"v12.0","fixture":true}\n')
        self.git("add", "docs/ARGESIM_Buchstand.json")
        self.git("commit", "--quiet", "-m", "Synthetic artifact-only child")
        self.release_commit = self.git("rev-parse", "HEAD")
        self.manifest_sha = digest(self.manifest.read_bytes())
        self.entries = {
            "ARGESIM_Full_Rechenlabor.zip": fake_full_zip(),
            "m14_offline_acceptance.json": b'{"fixture":"M14"}\n',
            "state/coverage/w08_page_coverage_matrix.json": b'{"fixture":"W08"}\n',
            "state/findings/findings_db_v11.json": b'{"fixture":"findings"}\n',
            "state/reviews/critic.json": b'{"fixture":"critic"}\n',
            "state/reviews/challenger.json": b'{"fixture":"challenger"}\n',
            "state/reviews/auditor.json": b'{"fixture":"auditor"}\n',
            "state/reviews/success_auditor.json": b'{"fixture":"success auditor"}\n',
            "renders/band1/page-1.png": b"synthetic W08 render\n",
        }
        for gate in ("fast", "numerical", "laboratory", "scientific", "publication"):
            self.entries[f"gates/{gate}_report.json"] = b'{"fixture":"gate report"}\n'
        self.bundle_sha = self.write_bundle()

    def git(self, *args):
        return subprocess.check_output(
            [
                "git", "-C", str(self.checkout), "-c", "user.name=Fixture",
                "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                "-c", "core.hooksPath=/dev/null", *args,
            ],
            text=True,
        ).strip()

    def write_bundle(self, extra=None):
        with tarfile.open(self.bundle, "w") as archive:
            for name in ("gates", "renders", "state"):
                directory = tarfile.TarInfo(name)
                directory.type = tarfile.DIRTYPE
                archive.addfile(directory)
            for name, data in self.entries.items():
                member = tarfile.TarInfo(name)
                member.size = len(data)
                member.mode = 0o777
                archive.addfile(member, io.BytesIO(data))
            if extra is not None:
                archive.addfile(extra)
        return digest(self.bundle.read_bytes())

    def stage(self, **overrides):
        args = {
            "bundle": self.bundle,
            "checkout": self.checkout,
            "runner-temp": self.runner,
            "release-commit": self.release_commit,
            "manifest-sha256": self.manifest_sha,
            "bundle-sha256": self.bundle_sha,
        }
        args.update(overrides)
        command = [sys.executable, "-B", str(HELPER)]
        for flag, value in args.items():
            command.extend([f"--{flag}", str(value)])
        return subprocess.run(command, capture_output=True, text=True, timeout=5)

    def assert_rejected(self, result, message=None):
        self.assertNotEqual(result.returncode, 0)
        if message:
            self.assertIn(message, result.stderr)
        self.assertEqual(list(self.runner.iterdir()), [])

    def test_exact_owner_tuple_stages_byte_identical_inputs(self):
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        files = {
            str(path.relative_to(self.destination)): path.read_bytes()
            for path in self.destination.rglob("*")
            if path.is_file()
        }
        self.assertEqual(files, self.entries)
        self.assertEqual(list(self.runner.iterdir()), [self.destination])
        self.assertEqual(self.destination.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.destination / "m14_offline_acceptance.json").stat().st_mode & 0o111, 0)
        self.assertFalse((self.runner / "argesim-release-trust-roots.json").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_missing_and_mismatched_owner_pins_are_rejected(self):
        for overrides, message in (
            ({"bundle-sha256": ""}, "malformed owner pins"),
            ({"release-commit": self.source_commit}, "authorized release commit"),
            ({"manifest-sha256": "0" * 64}, "checkout manifest"),
            ({"bundle-sha256": "0" * 64}, "evidence archive does not match"),
        ):
            with self.subTest(overrides=overrides):
                self.assert_rejected(self.stage(**overrides), message)
        self.manifest.write_bytes(b"manifest modified after checkout\n")
        self.assert_rejected(self.stage(), "checkout manifest")

    def test_tampered_delivery_is_rejected(self):
        with self.bundle.open("ab") as archive:
            archive.write(b"altered transport bytes")
        self.assert_rejected(self.stage(), "evidence archive does not match")

    def test_unsafe_archive_members_are_rejected_even_with_matching_digest(self):
        for name, entry_type in (
            ("../escape", tarfile.REGTYPE),
            (str(self.runner / "escape"), tarfile.REGTYPE),
            ("gates/../../escape", tarfile.REGTYPE),
            ("state//alias", tarfile.REGTYPE),
            ("state/./alias", tarfile.REGTYPE),
            ("state/back\\slash", tarfile.REGTYPE),
            ("state/directory-link", tarfile.SYMTYPE),
            ("state/regular-hardlink", tarfile.LNKTYPE),
            ("state/fifo", tarfile.FIFOTYPE),
            ("gates/fast_report.json", tarfile.REGTYPE),
            ("argesim-release-trust-roots.json", tarfile.REGTYPE),
        ):
            with self.subTest(name=name, entry_type=entry_type):
                member = tarfile.TarInfo(name)
                member.type = entry_type
                member.linkname = "gates/fast_report.json"
                archive_sha = self.write_bundle(member)
                self.assert_rejected(self.stage(**{"bundle-sha256": archive_sha}))
                self.assertFalse((self.runner.parent / "escape").exists())

    def test_unreadable_or_truncated_input_leaves_no_stage(self):
        link = self.bundle.with_suffix(".link")
        link.symlink_to(self.bundle)
        self.assert_rejected(self.stage(bundle=link))
        fifo = self.bundle.with_suffix(".fifo")
        os.mkfifo(fifo)
        self.assert_rejected(self.stage(bundle=fifo))
        with tarfile.open(self.bundle, "w") as archive:
            member = tarfile.TarInfo("gates/a.json")
            member.size = 1024
            archive.addfile(member, io.BytesIO(b"0" * member.size))
        truncated = self.bundle.read_bytes()[:600]
        self.bundle.write_bytes(truncated)
        self.assert_rejected(self.stage(**{"bundle-sha256": digest(truncated)}))

    def test_concurrent_staging_has_one_complete_winner(self):
        with ThreadPoolExecutor(max_workers=2) as workers:
            first = workers.submit(self.stage)
            second = workers.submit(self.stage)
            results = [first.result(), second.result()]
        self.assertEqual(sorted(result.returncode for result in results), [0, 1])
        self.assertEqual(list(self.runner.iterdir()), [self.destination])
        self.assertEqual(
            (self.destination / "ARGESIM_Full_Rechenlabor.zip").read_bytes(),
            self.entries["ARGESIM_Full_Rechenlabor.zip"],
        )

    def test_existing_stage_is_preserved(self):
        self.destination.mkdir()
        sentinel = self.destination / "prior"
        sentinel.write_bytes(b"previous stage")
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(sentinel.read_bytes(), b"previous stage")
        self.assertEqual(list(self.runner.iterdir()), [self.destination])


if __name__ == "__main__":
    unittest.main()
