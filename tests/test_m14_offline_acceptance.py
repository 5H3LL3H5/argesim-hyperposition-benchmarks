"""Offline package contract tests; no release builds or archive extraction."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from labs._shared import field_loader
from scripts import m14_offline_acceptance as acceptance


REPO = Path(__file__).resolve().parents[1]
BASE_COMMIT = "c2359c59a02970d533c25f5f3cb650f4ff4c1353"
EXPECTED_EDITION = "v12.0"
FIELD_INDEX = "docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json"
MINI_ROOT = "labs/_mini_experiments"
CORE_LABS = frozenset({
    "core_bachelor",
    "cp2_feldlabor",
    "cp2_genauigkeit",
    "kavitaet_verlauf",
    "pdes_partitionierung",
    "qss_pruefung",
    "revisionspruefung",
})
FULL_LABS = CORE_LABS | {
    "bildpruefung",
    "codano",
    "cp2_operatoren",
    "cp_dynamik",
    "fno_benchmarks",
    "fno_transfer",
    "kavitaet_kleingitter",
    "kavitaet_vollgitter",
    "messplanung",
    "modaloperator",
    "operator_vergleich",
    "physik_residual",
    "transferatlas",
}
MINIS = frozenset({
    "me01_euler_energy_growth",
    "me02_rk_convergence_order",
    "me03_stability_limits",
    "me04_stiffness",
    "me05_newton_convergence",
    "me06_dae_constraint_drift",
    "me07_qss_event_sequences",
    "me08_quantization_accuracy",
    "me09_scheduler_complexity",
    "me10_pdes_synchronization",
    "me11_negative_speedups_false_sharing",
    "me12_pde_grid_convergence_mol",
    "me13_lbm_d2q9_boundary_conditions",
    "me14_fourier_spectral_truncation",
    "me15_elementary_neural_operator",
    "me16_pod_model_reduction",
    "me17_kalman_estimation",
    "me18_mpc_receding_horizon",
})


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=True,
        timeout=15,
    ).stdout


def _mini_fixture() -> dict[str, bytes]:
    names = (
        f"{MINI_ROOT}/{mini}/{filename}"
        for mini in sorted(MINIS)
        for filename in ("README.md", "SHA256SUMS", "contract.json", "run.py")
    )
    return {name: (REPO / name).read_bytes() for name in names}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checksum_line(name: str, data: bytes) -> bytes:
    return f"{_sha(data)}  {name}\n".encode("ascii")


def _build_metadata(variant: str, commit: str, *, core_all: bool = False) -> bytes:
    return json.dumps({
        "commit": commit,
        "schema_version": 1,
        "edition": EXPECTED_EDITION,
        "variant": variant,
        "core_all": core_all,
    }).encode("ascii")


def _zip_bytes(entries: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return out.getvalue()


def _alternate_checkout(directory: Path, commit: str, files: dict[str, bytes]) -> Path:
    """Expose real Git objects in a scratch repository with controlled disk bytes."""
    repo = directory / "repo"
    repo.mkdir()
    _git(repo, "init", "--quiet", "--template=")
    objects = _git(REPO, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    alternates = repo / ".git" / "objects" / "info" / "alternates"
    alternates.write_bytes(objects)
    _git(repo, "update-ref", "HEAD", commit)
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return repo


class NoExtractionTestCase(unittest.TestCase):
    def setUp(self) -> None:
        for method in ("extract", "extractall"):
            patcher = mock.patch.object(
                zipfile.ZipFile, method,
                side_effect=AssertionError("M14 unit tests must not extract archives"),
            )
            patcher.start()
            self.addCleanup(patcher.stop)


class FieldArchiveTests(NoExtractionTestCase):
    archive_name = "Example_Fields.zip"
    member_name = "fields/example.csv"
    payload = b"x,value\n0,3\n"

    def setUp(self) -> None:
        super().setUp()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.index_path = self.root / FIELD_INDEX
        self.directory = self.index_path.parent
        self.directory.mkdir(parents=True)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("ARGESIM_FIELD_PAKETE_DIR", None)
        self.zip_data = _zip_bytes({self.member_name: self.payload})
        midpoint = len(self.zip_data) // 2
        self.parts = [f"{self.archive_name}.{i:03d}" for i in (1, 2)]
        chunks = (self.zip_data[:midpoint], self.zip_data[midpoint:])
        for name, data in zip(self.parts, chunks):
            (self.directory / name).write_bytes(data)
        self.record = {
            "parts": self.parts,
            "sha256": hashlib.sha256(self.zip_data).hexdigest(),
            "size": len(self.zip_data),
        }
        self.write_index()

    def write_index(self) -> None:
        self.index_path.write_text(
            json.dumps({self.archive_name: self.record}), encoding="ascii"
        )

    def test_valid_two_part_zip_verifies_with_structure_and_member_count(self) -> None:
        report = field_loader.verify_all(
            index_path=self.index_path, check_zip_structure=True,
        )
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["archives_verified"], 1)
        self.assertEqual(report["total_bytes"], len(self.zip_data))
        self.assertEqual(report["archives"][0]["parts"], 2)
        self.assertEqual(report["archives"][0]["member_count"], 1)
        self.assertEqual(report["archives"][0]["sha256"], self.record["sha256"])
        verdict = acceptance.validate_field_result(
            report, {"returncode": 0}, self.root, {self.archive_name: self.record},
        )
        self.assertEqual(verdict["status"], "PASS")
        with field_loader.open_field_archive(
            self.archive_name, index_path=self.index_path,
        ) as archive:
            self.assertEqual(archive.read(self.member_name), self.payload)

    def test_acceptance_field_index_requires_ordered_part_names(self) -> None:
        actual = acceptance.field_records({self.archive_name: self.record})
        self.assertEqual(actual, {self.archive_name: self.record})
        wrong_record = dict(self.record, parts=self.parts[::-1])
        with self.assertRaisesRegex(acceptance.Invalid, "ordered split part"):
            acceptance.field_records({self.archive_name: wrong_record})

    def test_acceptance_rejects_loader_result_disagreeing_with_manifest(self) -> None:
        report = field_loader.verify_all(
            index_path=self.index_path, check_zip_structure=True,
        )
        report["archives"][0]["sha256"] = "0" * 64
        verdict = acceptance.validate_field_result(
            report, {"returncode": 0}, self.root, {self.archive_name: self.record},
        )
        self.assertEqual(verdict["status"], "FAIL")
        self.assertIn(self.archive_name, verdict["reason"])

    def test_pinned_field_index_conforms_to_acceptance_metadata(self) -> None:
        payload = json.loads((REPO / FIELD_INDEX).read_bytes())
        normalized = acceptance.field_records(payload)
        self.assertEqual(len(normalized), 10)
        parts = normalized["CP2_Operatorfelder.zip"]["parts"]
        self.assertEqual(len(parts), 11)
        self.assertEqual(parts[0], "CP2_Operatorfelder.zip.001")
        self.assertEqual(parts[-1], "CP2_Operatorfelder.zip.011")

    def test_missing_split_part_is_rejected(self) -> None:
        (self.directory / self.parts[1]).unlink()
        with self.assertRaisesRegex(FileNotFoundError, r"missing part"):
            field_loader.verify_all(index_path=self.index_path)

    def test_wrong_manifest_size_is_rejected(self) -> None:
        self.record["size"] += 1
        self.write_index()
        with self.assertRaisesRegex(ValueError, r"(?i)size mismatch"):
            field_loader.verify_all(index_path=self.index_path)

    def test_wrong_split_order_fails_digest_despite_equal_size(self) -> None:
        self.record["parts"] = self.parts[::-1]
        self.write_index()
        with self.assertRaisesRegex(ValueError, r"(?i)sha-?256 mismatch"):
            field_loader.verify_all(index_path=self.index_path)

    def test_matching_part_digest_does_not_mask_member_crc_failure(self) -> None:
        # Exercise the CRC failure signal with valid split parts. No invalid ZIP
        # is made or extracted, and SHA-256/size checks still run for real.
        with mock.patch.object(
            zipfile.ZipFile, "testzip", return_value=self.member_name,
        ) as crc:
            with self.assertRaisesRegex(ValueError, r"(?i)corrupt|crc"):
                field_loader.verify_all(
                    index_path=self.index_path, check_zip_structure=True,
                )
        crc.assert_called_once()


class AcceptanceCliTests(NoExtractionTestCase):
    """Exercise CLI and static gates, never stage or execute the packaged code."""

    field_archive = "Example_Fields.zip"
    field_name = "rechenlabor/example_fields/table.csv"
    field_bytes = b"x,value\n0,3\n"

    @classmethod
    def setUpClass(cls) -> None:
        cls.canonical = _mini_fixture()
        for lab in FULL_LABS:
            root = f"labs/{lab}"
            config = json.dumps({
                "lab_id": lab, "required_dependencies": [],
                "field_archives": [cls.field_archive] if lab == "core_bachelor" else [],
            }).encode("ascii")
            sample = b"x,value\n0,3\n"
            cls.canonical.update({
                f"{root}/config/lab_config.json": config,
                f"{root}/SHA256SUMS": _checksum_line("config/lab_config.json", config),
                f"{root}/results/sample.csv": sample,
                f"{root}/results/SHA256SUMS": _checksum_line(
                    "results/sample.csv", sample,
                ),
            })
        for name in (
            "argesim_benchmarks/__init__.py",
            "argesim_benchmarks/runtime.py",
            "nsa_devs/__init__.py",
            "labs/_shared/__init__.py",
            "labs/_shared/field_loader.py",
            "labs/_shared/lab_runtime.py",
        ):
            cls.canonical[name] = b"# Inert fixture\n"
        data = _zip_bytes({cls.field_name: cls.field_bytes})
        parts = [f"{cls.field_archive}.{i:03d}" for i in (1, 2)]
        catalog = {cls.field_archive: {
            "size": len(data), "sha256": _sha(data), "parts": parts,
        }}
        index_text = json.dumps(catalog, indent=2) + "\n"
        cls.canonical[FIELD_INDEX] = index_text.encode("ascii")
        midpoint = len(data) // 2
        directory = FIELD_INDEX.rsplit("/", 1)[0]
        for part, content in zip(parts, (data[:midpoint], data[midpoint:])):
            cls.canonical[f"{directory}/{part}"] = content
        cls.canonical[acceptance.C18_TRACES] = b"time_s,thickening,force\n0.0,0.0,0.0\n"
        cls.canonical[acceptance.C18_NOTICE] = b"# Fixture provenance\n"
        cls.tree = {name: ("100644", "blob", "", len(data))
                    for name, data in cls.canonical.items()}
        cls.tree[acceptance.release_archive_guard.BUILDER] = ("100644", "blob", "producer", 32)

    @staticmethod
    def mock_runtime_success(report, *_args) -> None:
        for gate in ("A07", "A09", "A10"):
            report["gates"][gate].update(status="PASS", evidence={"mocked": True})

    def verdict(
        self, *, core_labs=CORE_LABS, full_labs=FULL_LABS, drop_mini=None,
        extra_mini=None, tamper=False, block=False, omit_c18_notice=False, alter_c18_notice=False,
    ) -> tuple[int, dict]:
        variants = {}
        for variant, labs in (("core", core_labs), ("full", full_labs)):
            files = {
                path: data for path, data in self.canonical.items()
                if path.split("/")[0] != "labs"
                or path.split("/")[1] in labs | {"_mini_experiments", "_shared"}
            }
            files["M14_BUILD.json"] = _build_metadata(variant, BASE_COMMIT)
            if variant == "full":
                files[self.field_name] = self.field_bytes
            variants[variant] = files
        if omit_c18_notice:
            del variants["core"][acceptance.C18_NOTICE]
        if alter_c18_notice:
            variants["full"][acceptance.C18_NOTICE] = b"Altered fixture provenance\n"
        if drop_mini:
            files = variants["full"]
            for path in list(files):
                if path.startswith(f"{MINI_ROOT}/{drop_mini}/"):
                    del files[path]
        if extra_mini:
            variants["core"][f"{MINI_ROOT}/{extra_mini}/README.md"] = b"Extra lesson\n"
        if tamper:
            root = f"{MINI_ROOT}/me01_euler_energy_growth"
            path = f"{root}/README.md"
            changed = self.canonical[path].replace(b"Euler", b"EulEr", 1)
            self.assertNotEqual(changed, self.canonical[path])
            variants["core"][path] = changed
            variants["core"][f"{root}/SHA256SUMS"] = b"".join(
                _checksum_line(name, variants["core"][f"{root}/{name}"])
                for name in ("README.md", "contract.json", "run.py")
            )

        def git_digests(_repo, _tree, names):
            return {name: _sha(self.canonical[name]) for name in names}

        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            directory = Path(temp)
            output = directory / "report.json"
            argv = ["--repo", str(REPO), "--commit", BASE_COMMIT,
                    "--output", str(output), "--timeout", "5"]
            for variant, entries in variants.items():
                path = directory / f"{variant}.zip"
                path.write_bytes(_zip_bytes(entries))
                argv.extend([f"--{variant}", str(path)])
            stack.enter_context(mock.patch.object(
                acceptance.release_archive_guard, "revision", return_value=EXPECTED_EDITION,
            ))
            stack.enter_context(mock.patch.multiple(
                acceptance,
                confirm_commit=mock.Mock(return_value="fixture-tree"),
                git_tree=mock.Mock(return_value=self.tree),
                git_content=lambda _repo, _tree, name, _limit: self.canonical[name],
                git_digests=git_digests,
                # This fixture exercises the canonical paths, not legacy aliases.
                legacy_selection=mock.Mock(return_value={}),
                ADAPTATIONS={},
                stage_snapshot=mock.Mock(side_effect=AssertionError("Must not stage")),
            ))
            if block:
                blocker = acceptance.Blocked("Fixture offline runner unavailable")
                stack.enter_context(mock.patch.object(
                    acceptance, "offline_runner", side_effect=blocker,
                ))
            else:
                stack.enter_context(mock.patch.object(
                    acceptance, "_accept_execution",
                    side_effect=self.mock_runtime_success,
                ))
            code = acceptance.main(argv)
            return code, json.loads(output.read_text(encoding="ascii"))

    def test_default_core_seven_full_twenty_and_eighteen_minis_pass(self) -> None:
        code, report = self.verdict()
        self.assertEqual((code, report["status"], report["exit_code"]), (0, "PASS", 0))
        self.assertEqual(report["schema_version"], 1)
        gates = report["gates"]
        for variant, expected in (("core", CORE_LABS), ("full", FULL_LABS)):
            with self.subTest(variant=variant):
                labs = gates["A02"]["evidence"]["variants"][variant]
                minis = gates["A03"]["evidence"]["variants"][variant]
                self.assertEqual(labs["actual"], sorted(expected))
                self.assertEqual(minis["actual"], sorted(MINIS))

    def test_default_core_rejects_extra_lab_and_full_rejects_missing_lab(self) -> None:
        code, report = self.verdict(
            core_labs=CORE_LABS | {"codano"}, full_labs=FULL_LABS - {"codano"},
        )
        self.assertEqual((code, report["status"]), (1, "FAIL"))
        gate = report["gates"]["A02"]
        self.assertEqual(gate["status"], "FAIL")
        self.assertEqual(gate["evidence"]["variants"]["core"]["unexpected"], ["codano"])
        self.assertEqual(gate["evidence"]["variants"]["full"]["missing"], ["codano"])

    def test_missing_and_extra_minis_fail_the_inventory_gate(self) -> None:
        missing, extra = "me18_mpc_receding_horizon", "me19_extra_baseline"
        code, report = self.verdict(drop_mini=missing, extra_mini=extra)
        self.assertEqual((code, report["status"]), (1, "FAIL"))
        gate = report["gates"]["A03"]
        self.assertEqual(gate["status"], "FAIL")
        self.assertEqual(gate["evidence"]["variants"]["full"]["missing"], [missing])
        self.assertEqual(gate["evidence"]["variants"]["core"]["unexpected"], [extra])
        self.assertEqual(report["gates"]["A09"]["status"], "NOT_RUN")

    def test_repaired_checksum_manifest_cannot_mask_stale_bytes(self) -> None:
        code, report = self.verdict(tamper=True)
        self.assertEqual((code, report["status"]), (1, "FAIL"))
        self.assertEqual(report["gates"]["A05"]["status"], "PASS")
        gate = report["gates"]["A04"]
        self.assertEqual(gate["status"], "FAIL")
        mini = f"{MINI_ROOT}/me01_euler_energy_growth"
        self.assertEqual(gate["evidence"]["variants"]["core"]["changed"], [
            f"{mini}/README.md", f"{mini}/SHA256SUMS",
        ])

    def test_c18_notice_is_required_and_byte_checked(self) -> None:
        code, report = self.verdict(omit_c18_notice=True, alter_c18_notice=True)
        self.assertEqual((code, report["status"]), (1, "FAIL"))
        variants = report["gates"]["A04"]["evidence"]["variants"]
        self.assertEqual(variants["core"]["missing"], [acceptance.C18_NOTICE])
        self.assertEqual(variants["full"]["changed"], [acceptance.C18_NOTICE])

    def test_c18_notice_not_packaged_without_the_canonical_trace(self) -> None:
        tree = {acceptance.C18_NOTICE: ("100644", "blob", "", 0)}
        self.assertNotIn(acceptance.C18_NOTICE, acceptance.select_members(tree, CORE_LABS, {}))
        with self.assertRaisesRegex(acceptance.Invalid, "C18 traces"):
            acceptance.select_members({acceptance.C18_TRACES: ("100644", "blob", "", 0)}, CORE_LABS, {})

    def test_unavailable_offline_runner_reports_environment_blocker(self) -> None:
        code, report = self.verdict(block=True)
        self.assertEqual((code, report["status"], report["exit_code"]),
                         (2, "ENV_BLOCKER", 2))
        blocked = report["gates"]["A07"]
        self.assertEqual(blocked["status"], "ENV_BLOCKER")
        self.assertIn(
            "Fixture offline runner unavailable", blocked["evidence"]["reason"],
        )


class BuildMetadataTests(NoExtractionTestCase):
    def check_metadata(self, content: bytes, variant: str = "core") -> dict:
        name = "M14_BUILD.json"
        data = _zip_bytes({name: content})
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return acceptance.build_metadata(
                archive, variant, BASE_COMMIT, EXPECTED_EDITION, {name: _sha(content)},
            )

    def test_full_metadata_labels_full_without_core_all(self) -> None:
        metadata = self.check_metadata(_build_metadata("full", BASE_COMMIT), "full")
        self.assertEqual(metadata["commit"], BASE_COMMIT)
        self.assertEqual(metadata["edition"], EXPECTED_EDITION)
        self.assertEqual(metadata["schema_version"], 1)
        self.assertIs(metadata["core_all"], False)

    def test_mismatched_or_missing_edition_is_rejected(self) -> None:
        metadata = json.loads(_build_metadata("core", BASE_COMMIT))
        for edition in ("v11.1", None):
            with self.subTest(edition=edition):
                candidate = dict(metadata, edition=edition)
                if edition is None:
                    del candidate["edition"]
                with self.assertRaisesRegex(acceptance.Invalid, "edition"):
                    self.check_metadata(json.dumps(candidate).encode("ascii"))

    def test_archive_of_wrong_variant_is_rejected(self) -> None:
        with self.assertRaisesRegex(acceptance.Invalid, "variant"):
            self.check_metadata(_build_metadata("full", BASE_COMMIT))

    def test_mismatched_full_commit_is_rejected(self) -> None:
        with self.assertRaisesRegex(acceptance.Invalid, "commit"):
            self.check_metadata(_build_metadata("core", "0" * 40))

    def test_full_cannot_claim_core_all(self) -> None:
        content = _build_metadata("full", BASE_COMMIT, core_all=True)
        with self.assertRaisesRegex(acceptance.Invalid, "core_all"):
            self.check_metadata(content, "full")

    def test_core_all_must_be_a_boolean_not_an_integer(self) -> None:
        metadata = json.loads(_build_metadata("core", BASE_COMMIT))
        metadata["core_all"] = 0
        with self.assertRaisesRegex(acceptance.Invalid, "boolean"):
            self.check_metadata(json.dumps(metadata).encode("ascii"))


class ChecksumManifestTests(NoExtractionTestCase):
    mini = f"{MINI_ROOT}/me01_euler_energy_growth"
    lab = "labs/core_bachelor"

    @classmethod
    def setUpClass(cls) -> None:
        cls.mini_files = _mini_fixture()

    def reports(self, changes: dict[str, bytes | None] | None = None) -> dict:
        entries = dict(self.mini_files)
        readme = b"Sample lab documentation\n"
        result = b"sample,value\n1,2\n"
        entries.update({
            f"{self.lab}/README.md": readme,
            f"{self.lab}/results/table.csv": result,
            f"{self.lab}/SHA256SUMS": _checksum_line("README.md", readme),
            f"{self.lab}/results/SHA256SUMS": _checksum_line(
                "results/table.csv", result,
            ),
        })
        for name, content in (changes or {}).items():
            if content is None:
                del entries[name]
            else:
                entries[name] = content
        hashes = {name: _sha(content) for name, content in entries.items()}
        with zipfile.ZipFile(io.BytesIO(_zip_bytes(entries))) as archive:
            return acceptance.verify_manifests(archive, hashes, {"core_bachelor"})

    def test_checked_in_mini_manifests_and_sample_lab_manifests_match(self) -> None:
        report = self.reports()
        self.assertEqual(report["errors"], [])
        self.assertEqual(len(report["manifests"]), 20)
        self.assertEqual(report["manifests"][f"{self.mini}/SHA256SUMS"]["checked"], 3)

    def test_manifest_detects_changed_mini_payload(self) -> None:
        report = self.reports({f"{self.mini}/README.md": b"Changed lesson text\n"})
        self.assertEqual(report["errors"], [
            f"{self.mini}/SHA256SUMS: missing or changed manifest targets",
        ])
        self.assertEqual(
            report["manifests"][f"{self.mini}/SHA256SUMS"]["missing_or_changed"],
            ["README.md"],
        )

    def test_manifest_detects_missing_lab_result(self) -> None:
        report = self.reports({f"{self.lab}/results/table.csv": None})
        self.assertEqual(
            report["manifests"][f"{self.lab}/results/SHA256SUMS"]["missing_or_changed"],
            ["results/table.csv"],
        )
        self.assertTrue(report["errors"])

    def test_manifest_cannot_list_the_same_target_twice(self) -> None:
        line = _checksum_line("README.md", b"sample\n")
        with self.assertRaisesRegex(acceptance.Invalid, "Duplicate SHA256SUMS path"):
            acceptance.parse_sha256sums(line * 2)


@unittest.skipUnless(
    shutil.which("git") and (REPO / ".git").exists(), "needs local Git",
)
class GitProvenanceTests(NoExtractionTestCase):
    def test_archive_matching_disk_but_not_git_has_a_different_digest(self) -> None:
        name = f"{MINI_ROOT}/me01_euler_energy_growth/README.md"
        commit = _git(REPO, "rev-parse", "HEAD").decode("ascii").strip()
        checked_in = _git(REPO, "show", f"{commit}:{name}")
        stale = checked_in.replace(b"Euler", b"EulEr", 1)
        self.assertNotEqual(stale, checked_in)
        self.assertEqual(len(stale), len(checked_in))
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            directory = Path(temp)
            repo = _alternate_checkout(directory, commit, {name: stale})
            self.assertEqual((repo / name).read_bytes(), stale)
            acceptance.confirm_commit(repo, commit)
            tree = acceptance.git_tree(repo, commit)
            expected = acceptance.git_digests(repo, tree, {name})
            self.assertEqual(expected[name], hashlib.sha256(checked_in).hexdigest())
            for label, content in (("git", checked_in), ("stale", stale)):
                path = directory / f"{label}.zip"
                path.write_bytes(_zip_bytes({name: content}))
                _, _, actual = acceptance.inspect_zip(path, stack, {})
                if label == "git":
                    self.assertEqual(actual, expected)
                else:
                    self.assertNotEqual(actual, expected)


class ZipMetadataTests(NoExtractionTestCase):
    @staticmethod
    def validate(*infos: zipfile.ZipInfo) -> dict:
        # Only metadata crosses this seam, with no ZIP on disk or extraction API.
        return acceptance.zip_members(SimpleNamespace(infolist=lambda: list(infos)))

    def test_ordinary_stored_and_deflated_metadata_are_allowed(self) -> None:
        readme = zipfile.ZipInfo("labs/core_bachelor/README.md")
        data = zipfile.ZipInfo("labs/core_bachelor/results/table.csv")
        data.compress_type = zipfile.ZIP_DEFLATED
        self.assertEqual(self.validate(readme, data), {
            readme.filename: readme, data.filename: data,
        })

    def test_repeated_ordinary_member_name_is_rejected(self) -> None:
        info = zipfile.ZipInfo("labs/core_bachelor/README.md")
        with self.assertRaisesRegex(acceptance.Invalid, "Duplicate ZIP member"):
            self.validate(info, info)

    def test_unlisted_compression_is_rejected(self) -> None:
        info = zipfile.ZipInfo("labs/core_bachelor/README.md")
        info.compress_type = zipfile.ZIP_BZIP2
        with self.assertRaisesRegex(acceptance.Invalid, "Unsupported ZIP compression"):
            self.validate(info)

    def test_multidisk_metadata_is_rejected(self) -> None:
        info = zipfile.ZipInfo("labs/core_bachelor/README.md")
        info.volume = 1
        with self.assertRaisesRegex(acceptance.Invalid, "Multi-disk ZIP"):
            self.validate(info)

    def test_disagreeing_sizes_for_stored_metadata_are_rejected(self) -> None:
        info = zipfile.ZipInfo("labs/core_bachelor/README.md")
        info.file_size, info.compress_size = 2, 1
        with self.assertRaisesRegex(acceptance.Invalid, "Invalid stored size"):
            self.validate(info)

    def test_directory_attribute_is_not_regular_file_metadata(self) -> None:
        info = zipfile.ZipInfo("labs/core_bachelor/README.md")
        info.external_attr = 0x10
        with self.assertRaisesRegex(acceptance.Invalid, "Non-regular ZIP member"):
            self.validate(info)


class OuterZipTests(NoExtractionTestCase):
    def setUp(self) -> None:
        super().setUp()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "sample.zip"
        self.name = "labs/core_bachelor/README.md"
        self.content = b"Sample lab documentation\n"
        self.data = _zip_bytes({self.name: self.content})
        self.path.write_bytes(self.data)

    def test_outer_zip_checks_recorded_archive_and_member_checksums(self) -> None:
        evidence = {}
        with ExitStack() as stack:
            _, members, hashes = acceptance.inspect_zip(self.path, stack, evidence)
        self.assertEqual(set(members), {self.name})
        self.assertEqual(hashes, {self.name: hashlib.sha256(self.content).hexdigest()})
        self.assertEqual(evidence["sha256"], hashlib.sha256(self.data).hexdigest())
        self.assertEqual(evidence["crc_checked"], 1)

    def test_outer_zip_does_not_accept_a_crc_read_failure(self) -> None:
        # Change only the reader's in-memory expectation, not the benign ZIP.
        real_open = zipfile.ZipFile.open

        def open_with_wrong_crc(archive, info):
            info.CRC ^= 1
            try:
                return real_open(archive, info)
            finally:
                info.CRC ^= 1

        with ExitStack() as stack, mock.patch.object(
            zipfile.ZipFile, "open", open_with_wrong_crc,
        ):
            with self.assertRaisesRegex(zipfile.BadZipFile, "CRC-32"):
                acceptance.inspect_zip(self.path, stack, {})


class TmpdirHonoringTests(NoExtractionTestCase):
    def test_acceptance_temp_helpers_honor_tmpdir(self) -> None:
        field_zip = _zip_bytes({"rechenlabor/ex/a.csv": b"1\n"})
        record = {
            "parts": ["ex.zip.001"],
            "size": len(field_zip),
            "sha256": _sha(field_zip),
        }
        oid = "a" * 40
        tree = {"a.txt": ("100644", "blob", oid, 2)}
        proc = mock.MagicMock()
        proc.__enter__.return_value = proc
        proc.__exit__.return_value = False
        proc.stdout = io.BytesIO(f"{oid} blob 2\nhi\n".encode("ascii"))
        proc.wait.return_value = 0
        proc.poll.return_value = 0

        observed_bases: list[Path] = []

        def fake_offline_runner(_repo, base, _deps, _timeout):
            observed_bases.append(base)
            raise acceptance.Blocked("stop after scratch creation")

        report = {"gates": {k: {"status": "NOT_RUN"} for k in ("A07", "A09", "A10")}}
        with tempfile.TemporaryDirectory() as parent:
            custom_tmp = (Path(parent) / "custom_tmp").resolve()
            custom_tmp.mkdir()
            with (
                mock.patch.dict(os.environ, {"TMPDIR": str(custom_tmp)}),
                mock.patch.object(tempfile, "tempdir", None),
                mock.patch.object(
                    tempfile, "TemporaryFile", wraps=tempfile.TemporaryFile,
                ) as temp_file,
                mock.patch.object(acceptance, "git_content", return_value=field_zip),
                mock.patch.object(
                    acceptance, "git_command", return_value=(["git"], {}),
                ),
                mock.patch.object(subprocess, "Popen", return_value=proc),
                mock.patch.object(acceptance, "MINI_IDS", frozenset()),
                mock.patch.object(
                    acceptance, "offline_runner", side_effect=fake_offline_runner,
                ),
            ):
                self.assertEqual(tempfile.gettempdir(), str(custom_tmp))
                digests = acceptance.expanded_field_digests(
                    REPO, {}, {"ex.zip": record},
                )
                self.assertIn("rechenlabor/ex/a.csv", digests)
                self.assertEqual(
                    acceptance.git_digests(REPO, tree, {"a.txt"}),
                    {"a.txt": _sha(b"hi")},
                )
                acceptance._accept_execution(
                    report, REPO, {"core": (None, {}, {})}, {"core": set()}, {}, 5,
                )

        self.assertEqual(temp_file.call_count, 3)
        for call in temp_file.call_args_list:
            self.assertIsNone(call.kwargs.get("dir"))
        self.assertEqual(len(observed_bases), 1)
        self.assertEqual(observed_bases[0].parent, custom_tmp)
        self.assertTrue(observed_bases[0].name.startswith("m14-acceptance-"))


if __name__ == "__main__":
    unittest.main()
