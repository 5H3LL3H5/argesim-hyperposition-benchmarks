"""Security, YAML, negative-input, and CLI tests for cloud-pdf-validate.yml."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import yaml  # type: ignore[import-not-found]
except ImportError:
    yaml = None

from scripts import build_studienbuch
from scripts import validate_cloud_pdf_request as validator

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "cloud-pdf-validate.yml"
README_PATH = ROOT / ".github" / "workflows" / "README_cloud_pdf.md"
VALIDATOR_PATH = ROOT / "scripts" / "validate_cloud_pdf_request.py"

SAMPLE_MAIN_SHA = "97a2016bbbf13f758e0ccdfeb949046bf82ff0ab"
SAMPLE_SNAP_SHA = "c147dc63648b22917aa69596dae333eb1797b476"


def _load_yaml_no_duplicates(text: str) -> dict[object, object]:
    """Parse YAML strictly, rejecting duplicate mapping keys at any depth."""
    assert yaml is not None

    class NoDupYamlLoader(yaml.SafeLoader):
        pass

    def _construct_mapping(
        loader: yaml.SafeLoader,
        node: yaml.MappingNode,
        deep: bool = False,
    ) -> dict[object, object]:
        mapping: dict[object, object] = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in mapping:
                raise ValueError(f"Duplicate YAML mapping key: {key!r}")
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    NoDupYamlLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
        _construct_mapping,
    )
    loaded = yaml.load(text, Loader=NoDupYamlLoader)
    if not isinstance(loaded, dict):
        raise AssertionError("Workflow YAML root must be a mapping.")
    return loaded


def _extract_run_blocks_stdlib(text: str) -> list[str]:
    """Extract all step run: blocks using pure stdlib line scanning."""
    lines = text.splitlines()
    blocks: list[str] = []
    idx = 0
    while idx < len(lines):
        raw = lines[idx]
        match = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", raw)
        if not match:
            idx += 1
            continue
        base_indent = len(match.group(1))
        rest = match.group(2).strip()
        if rest in ("|", "|-", "|+", ">", ">-", ">+"):
            idx += 1
            block_lines: list[str] = []
            while idx < len(lines):
                nxt = lines[idx]
                if not nxt.strip():
                    block_lines.append("")
                    idx += 1
                    continue
                nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                if nxt_indent <= base_indent:
                    break
                block_lines.append(nxt)
                idx += 1
            blocks.append("\n".join(block_lines))
        else:
            blocks.append(rest)
            idx += 1
    return blocks


def _check_mapping_keys_stdlib(text: str) -> None:
    """Reject tabs and duplicate sibling mapping keys without third-party YAML."""
    lines = text.splitlines()
    stack: list[tuple[int, set[str]]] = []
    in_block_scalar_indent: int | None = None

    for lineno, raw in enumerate(lines, start=1):
        if "\t" in raw:
            raise AssertionError(f"Tab character found in YAML at line {lineno}.")
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(raw) - len(raw.lstrip(" "))
        if in_block_scalar_indent is not None:
            if indent > in_block_scalar_indent:
                continue
            in_block_scalar_indent = None

        if stripped.startswith("- "):
            # Reset mapping context at list item indentation so list items don't collide.
            while stack and stack[-1][0] >= indent:
                stack.pop()
            item_body = stripped[2:].strip()
            item_indent = indent + 2
            match = re.match(r"^([A-Za-z0-9_.-]+)\s*:(?:\s+(.*))?$", item_body)
            if match:
                key, rest = match.group(1), (match.group(2) or "").strip()
                stack.append((item_indent, {key}))
                if rest in ("|", "|-", "|+", ">", ">-", ">+"):
                    in_block_scalar_indent = indent
            continue

        while stack and stack[-1][0] > indent:
            stack.pop()

        match = re.match(r"^([A-Za-z0-9_.-]+)\s*:(?:\s+(.*))?$", stripped)
        if not match:
            continue
        key, rest = match.group(1), (match.group(2) or "").strip()
        if not stack or stack[-1][0] < indent:
            stack.append((indent, {key}))
        else:
            if key in stack[-1][1]:
                raise AssertionError(
                    f"Duplicate YAML key {key!r} at indent {indent} (line {lineno})."
                )
            stack[-1][1].add(key)

        if rest in ("|", "|-", "|+", ">", ">-", ">+"):
            in_block_scalar_indent = indent


class CloudPdfWorkflowYamlTests(unittest.TestCase):
    def test_workflow_and_readme_are_strict_ascii_and_no_cp2_refs(self):
        for path in (WORKFLOW_PATH, README_PATH, VALIDATOR_PATH):
            self.assertTrue(path.is_file(), f"Missing deliverable: {path}")
            raw = path.read_bytes()
            self.assertFalse(
                any(b > 0x7F for b in raw),
                f"Non-ASCII byte detected in {path}",
            )
            text = raw.decode("ascii")
            self.assertNotIn("cp2-qss-langlauf", text)

    def test_workflow_stdlib_structure_and_security_controls(self):
        text = WORKFLOW_PATH.read_text(encoding="ascii")
        _check_mapping_keys_stdlib(text)

        self.assertIn("workflow_dispatch:", text)
        for forbidden_trigger in ("pull_request:", "pull_request_target:", "push:"):
            self.assertNotIn(forbidden_trigger, text)

        self.assertIn("permissions:\n  contents: read", text)
        self.assertIn("permissions:\n      contents: read", text)
        self.assertIn("persist-credentials: false", text)
        self.assertIn("fetch-depth: 0", text)
        self.assertIn("filter: blob:none", text)
        self.assertIn("timeout-minutes: 45", text)
        self.assertIn(
            "group: cloud-pdf-validate-${{ inputs.commit_sha }}-${{ inputs.volume }}",
            text,
        )
        self.assertIn("cancel-in-progress: false", text)

        # Ensure zero ${{ inputs.* }} interpolation inside any run: block.
        run_blocks = _extract_run_blocks_stdlib(text)
        self.assertGreaterEqual(len(run_blocks), 4)
        for block in run_blocks:
            self.assertNotIn("${{ inputs.", block)
            self.assertNotIn("${{ github.event.inputs.", block)

        for pinned in (
            "numpy==2.2.6",
            "scipy==1.17.0",
            "pypdf==6.21.4",
            "matplotlib==3.10.8",
            "PyMuPDF==1.26.6",
        ):
            self.assertIn(pinned, text)

        for expected_snippet in (
            "scripts/validate_cloud_pdf_request.py",
            "debian:trixie-slim",
            '--volume "$BUILD_VOLUME" --output-dir /out',
            '--verify-pdf --volume "$BUILD_VOLUME" --output-dir /out',
            '--check --output-dir "$RUNNER_TEMP/studienbuch"',
            "ARGESIM_Cloud_PDF_Manifest.json",
            "workflow_ref",
            "workflow_sha",
            "source_commit_sha",
            "snapshot_ref",
            "pdf_verification_passed",
            "outputs_sha256",
            "ARGESIM-Cloud-PDF-Validation-${{ steps.validate.outputs.target_sha }}"
            "-${{ steps.validate.outputs.volume }}",
        ):
            self.assertIn(expected_snippet, text)

    @unittest.skipIf(yaml is None, "PyYAML not installed in this environment")
    def test_workflow_pyyaml_ast_and_no_duplicate_keys(self):
        text = WORKFLOW_PATH.read_text(encoding="ascii")
        doc = _load_yaml_no_duplicates(text)

        # PyYAML SafeLoader follows YAML 1.1 where unquoted "on" becomes True.
        on_section = doc.get("on") if "on" in doc else doc.get(True)
        self.assertIsInstance(on_section, dict)
        assert isinstance(on_section, dict)
        self.assertEqual(list(on_section.keys()), ["workflow_dispatch"])

        inputs = on_section["workflow_dispatch"]["inputs"]
        self.assertEqual(set(inputs.keys()), {"commit_sha", "snapshot_ref", "volume"})
        self.assertTrue(inputs["commit_sha"]["required"])
        self.assertEqual(inputs["commit_sha"]["type"], "string")
        self.assertTrue(inputs["snapshot_ref"]["required"])
        self.assertEqual(inputs["snapshot_ref"]["type"], "string")
        self.assertEqual(inputs["volume"]["type"], "choice")
        self.assertEqual(inputs["volume"]["default"], "band1")
        self.assertEqual(
            inputs["volume"]["options"],
            ["band1", "band2", "band3", "gesamtausgabe", "all"],
        )

        self.assertEqual(doc["permissions"], {"contents": "read"})
        concurrency = doc["concurrency"]
        self.assertEqual(
            concurrency["group"],
            "cloud-pdf-validate-${{ inputs.commit_sha }}-${{ inputs.volume }}",
        )
        self.assertIs(concurrency["cancel-in-progress"], False)

        jobs = doc["jobs"]
        self.assertEqual(list(jobs.keys()), ["validate-and-build"])
        job = jobs["validate-and-build"]
        self.assertEqual(job["permissions"], {"contents": "read"})
        self.assertLessEqual(job["timeout-minutes"], 45)

        checkout_steps = [
            step
            for step in job["steps"]
            if str(step.get("uses", "")).startswith("actions/checkout@")
        ]
        self.assertEqual(len(checkout_steps), 2)
        for step in checkout_steps:
            self.assertIs(step["with"]["persist-credentials"], False)
            self.assertEqual(step["with"]["fetch-depth"], 0)
        self.assertEqual(
            checkout_steps[0]["with"].get("ref"),
            "${{ github.event.repository.default_branch }}",
        )
        self.assertEqual(checkout_steps[0]["with"]["filter"], "blob:none")
        self.assertEqual(
            checkout_steps[1]["with"]["ref"],
            "${{ steps.validate.outputs.target_sha }}",
        )

        for step in job["steps"]:
            if "run" in step:
                self.assertNotIn("${{ inputs.", step["run"])
                self.assertNotIn("${{ github.event.inputs.", step["run"])
        wf_text = WORKFLOW_PATH.read_text(encoding="ascii")
        for token in (
            "INPUT_GITHUB_WORKFLOW_SHA: ${{ github.workflow_sha }}",
            "GITHUB_WORKFLOW_SHA: ${{ github.workflow_sha }}",
            "VALIDATOR_CHECKOUT_SHA: ${{ steps.validate.outputs.validator_checkout_sha }}",
            "MAIN_SHA: ${{ steps.validate.outputs.main_sha }}",
            "GITHUB_RUN_ID: ${{ github.run_id }}",
            "GITHUB_RUN_ATTEMPT: ${{ github.run_attempt }}",
        ):
            self.assertIn(token, wf_text)


class ValidateCloudPdfRequestUnitTests(unittest.TestCase):
    def test_commit_sha_validation_positive_and_negative(self):
        self.assertEqual(
            validator.validate_commit_sha(SAMPLE_SNAP_SHA), SAMPLE_SNAP_SHA
        )
        for bad_sha in (
            "",
            "main",
            "origin/main",
            "c147dc6",
            SAMPLE_SNAP_SHA.upper(),
            SAMPLE_SNAP_SHA + "a",
            SAMPLE_SNAP_SHA[:-1],
            "g" * 40,
            "$(whoami)",
            f" {SAMPLE_SNAP_SHA}",
            f"{SAMPLE_SNAP_SHA}\n",
        ):
            with self.subTest(bad_sha=bad_sha):
                with self.assertRaises(validator.ValidationError):
                    validator.validate_commit_sha(bad_sha)

    def test_snapshot_ref_validation_positive_and_negative(self):
        for good_ref in (
            "cloud/m9-snapshot-c147dc6",
            "cloud/2026/m9.1_rc-2",
        ):
            with self.subTest(good_ref=good_ref):
                self.assertEqual(validator.validate_snapshot_ref(good_ref), good_ref)

        for bad_ref in (
            "",
            "main",
            "refs/heads/main",
            "rev/m9-leitbeispiele",
            "cloud/",
            "cloud/../main",
            "cloud/foo..bar",
            "cloud//snap",
            "cloud/.hidden",
            "cloud/snap.",
            "cloud/snap.lock",
            "cloud/snap/",
            "cloud/$(whoami)",
            "cloud/foo bar",
            "cloud/foo;id",
            "cloud/foo@{0}",
        ):
            with self.subTest(bad_ref=bad_ref):
                with self.assertRaises(validator.ValidationError):
                    validator.validate_snapshot_ref(bad_ref)

    def test_volume_validation_positive_and_negative(self):
        for good_vol in ("band1", "band2", "band3", "gesamtausgabe", "all"):
            with self.subTest(good_vol=good_vol):
                self.assertEqual(validator.validate_volume(good_vol), good_vol)

        for bad_vol in ("", "1", "2", "3", "band4", "all ", "$(id)", "invalid"):
            with self.subTest(bad_vol=bad_vol):
                with self.assertRaises(validator.ValidationError):
                    validator.validate_volume(bad_vol)


class ValidateCloudPdfRequestGitIntegrationTests(unittest.TestCase):
    @staticmethod
    def _git(cwd: Path, *args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def test_git_snapshot_verification_accepts_cloud_and_rejects_main_or_mismatch(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bare_remote = tmp_path / "origin.git"
            seed = tmp_path / "seed"
            checkout = tmp_path / "checkout"

            self._git(tmp_path, "init", "--bare", str(bare_remote))
            self._git(tmp_path, "clone", str(bare_remote), str(seed))
            self._git(seed, "config", "user.name", "Test Bot")
            self._git(seed, "config", "user.email", "test@example.invalid")

            # Ancestor commit P, main commit M, cloud snapshot commit S, rev commit R.
            (seed / "README.txt").write_text("ancestor\n", encoding="ascii")
            self._git(seed, "add", "README.txt")
            self._git(seed, "commit", "-m", "ancestor")
            ancestor_sha = self._git(seed, "rev-parse", "HEAD")

            (seed / "README.txt").write_text("main\n", encoding="ascii")
            self._git(seed, "add", "README.txt")
            self._git(seed, "commit", "-m", "main")
            self._git(seed, "branch", "-M", "main")
            main_sha = self._git(seed, "rev-parse", "HEAD")
            self._git(seed, "push", "origin", "main")

            # Cloud snapshot commit branched off main.
            self._git(seed, "checkout", "-b", "cloud/m9-snapshot-c147dc6", "main")
            (seed / "snapshot.txt").write_text("snap\n", encoding="ascii")
            self._git(seed, "add", "snapshot.txt")
            self._git(seed, "commit", "-m", "snapshot")
            snap_sha = self._git(seed, "rev-parse", "HEAD")
            self._git(seed, "push", "origin", "cloud/m9-snapshot-c147dc6")

            # Cloud ref improperly pointing directly to main or ancestor.
            self._git(
                seed,
                "push",
                "origin",
                f"{main_sha}:refs/heads/cloud/points-to-main",
            )
            self._git(
                seed,
                "push",
                "origin",
                f"{ancestor_sha}:refs/heads/cloud/points-to-ancestor",
            )

            # Non-cloud rev branch.
            self._git(seed, "checkout", "-b", "rev/m9-leitbeispiele", "main")
            (seed / "rev.txt").write_text("rev\n", encoding="ascii")
            self._git(seed, "add", "rev.txt")
            self._git(seed, "commit", "-m", "rev")
            rev_sha = self._git(seed, "rev-parse", "HEAD")
            self._git(seed, "push", "origin", "rev/m9-leitbeispiele")

            # Simulate Step 1 shallow checkout on main.
            self._git(
                tmp_path,
                "clone",
                "--depth=1",
                "--branch",
                "main",
                f"file://{bare_remote}",
                str(checkout),
            )

            github_output = tmp_path / "github_output.txt"
            base_env = os.environ.copy()

            def run_cli(
                commit_sha: str, snapshot_ref: str, volume: str
            ) -> subprocess.CompletedProcess[str]:
                env = {
                    **base_env,
                    "INPUT_COMMIT_SHA": commit_sha,
                    "INPUT_SNAPSHOT_REF": snapshot_ref,
                    "INPUT_VOLUME": volume,
                    "GITHUB_OUTPUT": str(github_output),
                }
                return subprocess.run(
                    [
                        sys.executable,
                        str(VALIDATOR_PATH),
                        "--repo-root",
                        str(checkout),
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )

            # Prove a fresh --depth=1 checkout (never previously fetched) unshallows
            # and rejects a strict ancestor of origin/main on the first call.
            shallow_anc_checkout = tmp_path / "shallow_anc_checkout"
            self._git(
                tmp_path,
                "clone",
                "--depth=1",
                "--branch",
                "main",
                f"file://{bare_remote}",
                str(shallow_anc_checkout),
            )
            anc_res = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR_PATH),
                    "--repo-root",
                    str(shallow_anc_checkout),
                ],
                env={
                    **base_env,
                    "INPUT_COMMIT_SHA": ancestor_sha,
                    "INPUT_SNAPSHOT_REF": "cloud/points-to-ancestor",
                    "INPUT_VOLUME": "band1",
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(anc_res.returncode, 0)
            self.assertIn("ancestor of origin/main", anc_res.stderr)

            # Positive case: valid cloud snapshot commit on --depth=1 checkout.
            ok = run_cli(snap_sha, "cloud/m9-snapshot-c147dc6", "band1")
            self.assertEqual(ok.returncode, 0, msg=ok.stderr)
            out_map = dict(
                line.split("=", 1)
                for line in github_output.read_text(encoding="ascii").splitlines()
                if line
            )
            self.assertEqual(out_map["target_sha"], snap_sha)
            self.assertEqual(out_map["snapshot_ref"], "cloud/m9-snapshot-c147dc6")
            self.assertEqual(out_map["build_volume"], "band1")
            self.assertEqual(out_map["volume"], "band1")
            self.assertEqual(out_map["workflow_sha"], main_sha)
            self.assertEqual(out_map["validator_checkout_sha"], main_sha)
            self.assertEqual(out_map["main_sha"], main_sha)

            # Matching INPUT_GITHUB_WORKFLOW_SHA succeeds; mismatching fails closed.
            env_match = {
                **base_env,
                "INPUT_COMMIT_SHA": snap_sha,
                "INPUT_SNAPSHOT_REF": "cloud/m9-snapshot-c147dc6",
                "INPUT_VOLUME": "band1",
                "INPUT_GITHUB_WORKFLOW_SHA": main_sha,
            }
            ok_wf = subprocess.run(
                [sys.executable, str(VALIDATOR_PATH), "--repo-root", str(checkout)],
                env=env_match,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_wf.returncode, 0, msg=ok_wf.stderr)

            env_mismatch = {
                **env_match,
                "INPUT_GITHUB_WORKFLOW_SHA": ancestor_sha,
            }
            bad_wf = subprocess.run(
                [sys.executable, str(VALIDATOR_PATH), "--repo-root", str(checkout)],
                env=env_mismatch,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(bad_wf.returncode, 0)
            self.assertIn("GitHub workflow_sha", bad_wf.stderr)

            # Negative cases starting from a --depth=1 shallow Step 1 checkout:
            # verify_git_snapshot() must unshallow/fetch full DAG and reject
            # origin/main and strict ancestors of origin/main.
            for label, sha_arg, ref_arg, vol_arg in (
                ("rejects_main_name", "main", "cloud/m9-snapshot-c147dc6", "band1"),
                (
                    "rejects_origin_main_sha",
                    main_sha,
                    "cloud/points-to-main",
                    "band1",
                ),
                (
                    "rejects_ancestor_of_main_on_shallow_checkout",
                    ancestor_sha,
                    "cloud/points-to-ancestor",
                    "band1",
                ),
                ("rejects_rev_branch", rev_sha, "rev/m9-leitbeispiele", "band1"),
                ("rejects_short_sha", snap_sha[:7], "cloud/m9-snapshot-c147dc6", "band1"),
                (
                    "rejects_sha_mismatch",
                    rev_sha,
                    "cloud/m9-snapshot-c147dc6",
                    "band1",
                ),
                (
                    "rejects_injection_sha",
                    "$(whoami)",
                    "cloud/m9-snapshot-c147dc6",
                    "band1",
                ),
                ("rejects_traversal_ref", snap_sha, "cloud/../main", "band1"),
                (
                    "rejects_invalid_volume",
                    snap_sha,
                    "cloud/m9-snapshot-c147dc6",
                    "band4",
                ),
            ):
                with self.subTest(label=label):
                    res = run_cli(sha_arg, ref_arg, vol_arg)
                    self.assertNotEqual(res.returncode, 0)

    def test_rejects_unpinned_workflow_head_and_unexpected_ancestry_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bare_remote = tmp_path / "origin.git"
            seed = tmp_path / "seed"
            checkout = tmp_path / "checkout"

            self._git(tmp_path, "init", "--bare", str(bare_remote))
            self._git(tmp_path, "clone", str(bare_remote), str(seed))
            self._git(seed, "config", "user.name", "Test Bot")
            self._git(seed, "config", "user.email", "test@example.invalid")

            (seed / "README.txt").write_text("main\n", encoding="ascii")
            self._git(seed, "add", "README.txt")
            self._git(seed, "commit", "-m", "main")
            self._git(seed, "branch", "-M", "main")
            self._git(seed, "push", "origin", "main")

            self._git(seed, "checkout", "-b", "cloud/m9-snapshot-c147dc6", "main")
            (seed / "snapshot.txt").write_text("snap\n", encoding="ascii")
            self._git(seed, "add", "snapshot.txt")
            self._git(seed, "commit", "-m", "snapshot")
            snap_sha = self._git(seed, "rev-parse", "HEAD")
            self._git(seed, "push", "origin", "cloud/m9-snapshot-c147dc6")

            # Checkout cloned from the snapshot branch instead of default branch must fail closed.
            self._git(
                tmp_path,
                "clone",
                "--branch",
                "cloud/m9-snapshot-c147dc6",
                f"file://{bare_remote}",
                str(checkout),
            )
            with self.assertRaisesRegex(validator.ValidationError, "does not match"):
                validator.verify_git_snapshot(
                    checkout,
                    snap_sha,
                    "cloud/m9-snapshot-c147dc6",
                    fetch_remote=True,
                )

            # Unexpected git merge-base exit status (neither 0 nor 1) must fail closed.
            main_checkout = tmp_path / "main_checkout"
            self._git(
                tmp_path,
                "clone",
                "--branch",
                "main",
                f"file://{bare_remote}",
                str(main_checkout),
            )
            orig_run_git = validator._run_git

            def fake_run_git(repo_root: Path, args: list[str]):
                if args[:2] == ["merge-base", "--is-ancestor"]:
                    return subprocess.CompletedProcess(
                        args=["git", *args],
                        returncode=128,
                        stdout="",
                        stderr="fatal: bad object",
                    )
                return orig_run_git(repo_root, args)

            orig = validator._run_git
            validator._run_git = fake_run_git
            try:
                with self.assertRaisesRegex(validator.ValidationError, "failed unexpectedly"):
                    validator.verify_git_snapshot(
                        main_checkout,
                        snap_sha,
                        "cloud/m9-snapshot-c147dc6",
                        fetch_remote=True,
                    )
            finally:
                validator._run_git = orig


class BuildStudienbuchCliCompatibilityTests(unittest.TestCase):
    def test_build_studienbuch_cli_exposes_expected_flags_and_volumes(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_studienbuch.py"), "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        for token in (
            "--volume",
            "--output-dir",
            "--verify-pdf",
            "--check",
            "band1",
            "band2",
            "band3",
            "gesamtausgabe",
            "all",
        ):
            self.assertIn(token, proc.stdout)

        for vol in ("band1", "band2", "band3", "gesamtausgabe", "all"):
            resolved = build_studienbuch.resolve_volumes(vol)
            self.assertTrue(resolved)
        with self.assertRaises(ValueError):
            build_studienbuch.resolve_volumes("invalid")
