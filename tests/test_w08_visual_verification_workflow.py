"""Offline subprocess tests for the W08 coordinator workflow."""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import (  # noqa: E402
    common,
    run_didactic_gates,
    w08_pdf_page_audit,
)

CLI = (
    Path(__file__).resolve().parents[1]
    / "tools"
    / "review_workflows"
    / "w08_visual_verification_workflow.py"
)
EDITION_PDFS = {
    "band1": "ARGESIM_Band_I_Grundlagen.pdf",
    "band2": "ARGESIM_Band_II_Solvertechnik.pdf",
    "band3": "ARGESIM_Band_III_Anwendungen.pdf",
    "gesamtausgabe": "ARGESIM_SOLVER_STUDY.pdf",
}
PAGES = {
    "band1": (11, 22, 33, 44, 55, 66),
    "band2": (102,),
    "band3": (103,),
    "gesamtausgabe": (104,),
}
VERSION = "24.02.0"

PDFINFO = r"""
import re
import sys
from pathlib import Path

pdf = Path(sys.argv[-1]).read_bytes()
match = re.search(rb"<< /Type /Pages /Count ([0-9]+) /Kids \[", pdf)
if not pdf.startswith(b"%PDF-1.4\n") or not match:
    sys.exit("expected a blank PDF fixture")
print("Pages:          " + match[1].decode("ascii"))
"""
PDFTOPPM = """
import sys
from pathlib import Path

if sys.argv[1:] != ["-v"]:
    Path("unexpected-render").touch()
    sys.exit("the fixture only provides a local Poppler version")
print("pdftoppm version {version}", file=sys.stderr)
"""


def blank_pdf(count: int, tag: str) -> bytes:
    kids = " ".join(f"{index + 3} 0 R" for index in range(count))
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {count} /Kids [{kids}] >>",
        *["<< /Type /Page /Parent 2 0 R /MediaBox [0 0 1 1] >>"] * count,
    ]
    data = bytearray(f"%PDF-1.4\n% fixture {tag}\n".encode("ascii"))
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(data))
        data.extend(f"{number} 0 obj\n{obj}\nendobj\n".encode("ascii"))
    xref = len(data)
    entries = "".join(f"{offset:010d} 00000 n \n" for offset in offsets[1:])
    data.extend(
        (
            f"xref\n0 {len(offsets)}\n0000000000 65535 f \n{entries}"
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(data)


def pixel_png(gray: int) -> bytes:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(kind + payload)
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", crc)

    return b"\x89PNG\r\n\x1a\n" + b"".join(
        (
            chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)),
            chunk(b"IDAT", zlib.compress(bytes((0, gray)))),
            chunk(b"IEND", b""),
        )
    )


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Snapshot:
    path: Path
    data: bytes

    @property
    def digest(self) -> str:
        return sha256(self.data)

    def json(self) -> dict:
        return json.loads(self.data)


@dataclass(frozen=True)
class Inventory:
    pdf_dir: Path
    render_root: Path

    def pdf(self, edition: str) -> Path:
        return self.pdf_dir / EDITION_PDFS[edition]


class W08VisualVerificationWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory(prefix="w08-workflow-test-")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.install_tool("pdfinfo", PDFINFO)
        self.install_tool("pdftoppm", PDFTOPPM.format(version=VERSION))
        self.inventory = self.make_inventory("original", PAGES)
        self.env = {
            "HOME": str(self.root),
            "PATH": str(self.bin),
            "TMPDIR": str(self.root),
            "LC_ALL": "C",
            "TZ": "UTC",
        }

    def install_tool(self, name: str, source: str) -> None:
        tool = self.bin / name
        executable = shlex.quote(sys.executable)
        tool.write_text(
            f'#!/bin/sh\nexec {executable} -I -B -c {shlex.quote(source)} "$@"\n',
            encoding="ascii",
        )
        tool.chmod(0o700)

    def make_inventory(
        self, name: str, pages: dict[str, tuple[int, ...]]
    ) -> Inventory:
        inventory = Inventory(self.root / name / "pdf", self.root / name / "render")
        inventory.pdf_dir.mkdir(parents=True)
        for edition, values in pages.items():
            pdf = blank_pdf(len(values), f"{name}-{edition}")
            inventory.pdf(edition).write_bytes(pdf)
            folder = inventory.render_root / edition
            folder.mkdir(parents=True)
            width = len(str(len(values)))
            for number, value in enumerate(values, start=1):
                (folder / f"page-{number:0{width}d}.png").write_bytes(pixel_png(value))
        return inventory

    def run_cli(
        self, command: str, inventory: Inventory, **options: object
    ) -> subprocess.CompletedProcess[str]:
        argv = [
            sys.executable,
            "-I",
            "-B",
            str(CLI),
            command,
            "--pdf-dir",
            str(inventory.pdf_dir),
            "--render-root",
            str(inventory.render_root),
        ]
        for name, value in options.items():
            flag = "--" + name.replace("_", "-")
            if isinstance(value, Snapshot):
                argv.extend((flag, str(value.path), flag + "-sha256", value.digest))
            else:
                argv.extend((flag, str(value)))
        result = subprocess.run(
            argv,
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            check=False,
        )
        self.assertFalse(
            (self.root / "unexpected-render").exists(), "the CLI attempted to render"
        )
        return result

    def assert_ok(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))

    def assert_invalid(
        self, result: subprocess.CompletedProcess[str], *absent: Path
    ) -> None:
        self.assertNotEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertTrue(result.stderr.strip(), result.stdout)
        self.assertNotIn("Traceback (most recent call last)", result.stderr)
        for path in absent:
            self.assertFalse(path.exists() or path.is_symlink(), f"output at {path}")

    def read_snapshot(self, path: Path) -> Snapshot:
        data = path.read_bytes()
        data.decode("ascii")
        self.assertTrue(data.endswith(b"\n"))
        self.assertFalse(data.endswith(b"\n\n"))
        return Snapshot(path, data)

    def seal_json(self, label: str, document: dict) -> Snapshot:
        path = self.root / f"{label}.json"
        serialized = json.dumps(document, sort_keys=True, separators=(",", ":"))
        data = (serialized + "\n").encode("ascii")
        path.write_bytes(data)
        return Snapshot(path, data)

    def manifest(self, inventory: Inventory, label: str) -> Snapshot:
        output = self.root / f"{label}-manifest.json"
        result = self.run_cli("render-manifest", inventory, output=output)
        self.assert_ok(result)
        manifest = self.read_snapshot(output)
        self.assertIn(manifest.digest, result.stdout)
        return manifest

    def plan(
        self, inventory: Inventory, manifest: Snapshot, label: str, **old: Snapshot
    ) -> tuple[Snapshot, Snapshot]:
        state = self.root / f"{label}-state.json"
        shards = self.root / f"{label}-shards.json"
        self.assert_ok(
            self.run_cli(
                "plan-shards",
                inventory,
                manifest=manifest,
                state_out=state,
                shards_out=shards,
                batch_size=2,
                **old,
            )
        )
        return self.read_snapshot(state), self.read_snapshot(shards)

    def batch_document(self, manifest: Snapshot, shard: dict) -> dict:
        edition = shard["edition"]
        pages = manifest.json()["editions"][edition]["pages"]
        return {
            "schema_version": 1,
            "manifest_sha256": manifest.digest,
            "shard_id": shard["shard_id"],
            "pages": [
                {
                    "edition": edition,
                    "page_number": number,
                    "pdf_sha256": shard["pdf_sha256"],
                    "rendered_page_sha256": pages[number - 1]["rendered_page_sha256"],
                    "inspection_mode": "direct_page_image",
                    "review_status": "verified",
                    "reviewer_id": f"fixture-reviewer-{edition}",
                    "reviewer_model": "fixture-reviewer-model",
                    "verification_evidence": f"Fixture review of page {number}.",
                    "findings": [],
                }
                for number in shard["page_numbers"]
            ],
        }

    def ingest(
        self,
        inventory: Inventory,
        manifest: Snapshot,
        state: Snapshot,
        shards: Snapshot,
        batch: Snapshot,
        output: Path,
    ) -> Snapshot:
        self.assert_ok(
            self.run_cli(
                "ingest-batch",
                inventory,
                manifest=manifest,
                state=state,
                shards=shards,
                batch=batch,
                state_out=output,
            )
        )
        self.assertEqual(state.path.read_bytes(), state.data)
        return self.read_snapshot(output)

    def review_all(
        self,
        inventory: Inventory,
        manifest: Snapshot,
        state: Snapshot,
        shards: Snapshot,
        label: str,
        updates: dict[tuple[str, int], dict] | None = None,
    ) -> Snapshot:
        for index, shard in enumerate(shards.json()["shards"]):
            document = self.batch_document(manifest, shard)
            for row in document["pages"]:
                key = row["edition"], row["page_number"]
                if updates and key in updates:
                    row.update(updates[key])
            batch = self.seal_json(f"{label}-batch-{index}", document)
            state = self.ingest(
                inventory,
                manifest,
                state,
                shards,
                batch,
                self.root / f"{label}-next-{index}.json",
            )
        return state

    def initial_plan(self) -> tuple[Snapshot, Snapshot, Snapshot]:
        manifest = self.manifest(self.inventory, "original")
        state, shards = self.plan(self.inventory, manifest, "original")
        return manifest, state, shards

    def report(
        self, inventory: Inventory, manifest: Snapshot, state: Snapshot, **options: Path
    ) -> dict:
        result = self.run_cli(
            "status-report", inventory, manifest=manifest, state=state, **options
        )
        self.assert_ok(result)
        return json.loads(result.stdout)

    def assert_release(
        self,
        inventory: Inventory,
        manifest: Snapshot,
        state: Snapshot,
        status: str,
    ) -> None:
        result = self.run_cli(
            "validate-release", inventory, manifest=manifest, state=state
        )
        self.assertEqual(
            result.returncode == 0, status == "pass", (result.stdout, result.stderr)
        )
        self.assertEqual(json.loads(result.stdout)["status"], status)

    def test_full_workflow_covers_all_four_editions_and_is_reproducible(self) -> None:
        manifest, state, shards = self.initial_plan()
        self.assertEqual(self.manifest(self.inventory, "repeat").data, manifest.data)
        repeat_state, repeat_shards = self.plan(self.inventory, manifest, "repeat")
        self.assertEqual(repeat_state.data, state.data)
        self.assertEqual(repeat_shards.data, shards.data)
        data = manifest.json()
        self.assertEqual(data["schema_version"], 1)
        renderer = data["renderer"]
        self.assertEqual(renderer["tool"], "pdftoppm")
        self.assertIn(VERSION, renderer["version"])
        self.assertEqual(renderer["dpi"], 96)
        self.assertEqual(renderer["args"], ["-png", "-r", "96"])

        self.assertEqual(set(data["editions"]), set(EDITION_PDFS))
        expected = set()
        for edition, values in PAGES.items():
            record = data["editions"][edition]
            self.assertEqual(record["pdf_filename"], EDITION_PDFS[edition])
            self.assertEqual(
                record["pdf_sha256"], sha256(self.inventory.pdf(edition).read_bytes())
            )
            self.assertEqual(record["page_count"], len(values))
            self.assertEqual(
                record["pages"],
                [
                    {
                        "page_number": page,
                        "rendered_page_sha256": sha256(pixel_png(value)),
                        "path": f"{edition}/page-{page}.png",
                    }
                    for page, value in enumerate(values, start=1)
                ],
            )
            expected.update((edition, page) for page in range(1, len(values) + 1))

        self.assertEqual(state.json()["manifest_sha256"], manifest.digest)
        assignments = shards.json()
        self.assertEqual(assignments["schema_version"], 1)
        self.assertEqual(assignments["manifest_sha256"], manifest.digest)
        assigned = []
        shard_ids = set()
        for shard in assignments["shards"]:
            edition = shard["edition"]
            self.assertNotIn(shard["shard_id"], shard_ids)
            shard_ids.add(shard["shard_id"])
            self.assertEqual(
                shard["pdf_sha256"], data["editions"][edition]["pdf_sha256"]
            )
            self.assertTrue(1 <= len(shard["page_numbers"]) <= 2)
            assigned.extend((edition, page) for page in shard["page_numbers"])
        self.assertCountEqual(assigned, expected)

        before = self.report(self.inventory, manifest, state)
        self.assertEqual(before["total"], len(expected))
        self.assertEqual(before["pending"], len(expected))
        self.assertEqual(before["verified"], 0)
        self.assert_release(self.inventory, manifest, state, "fail")

        closures = [
            {
                "finding_id": f"fixture-{status}",
                "severity": "P3",
                "status": status,
                "verification_evidence": "Closure evidence in the fixture.",
            }
            for status in ("verified", "rejected_with_evidence")
        ]
        complete = self.review_all(
            self.inventory,
            manifest,
            state,
            shards,
            "verified",
            {("band1", 1): {"findings": closures}},
        )
        json_out = self.root / "report.json"
        markdown_out = self.root / "report.md"
        report = self.report(
            self.inventory,
            manifest,
            complete,
            json_out=json_out,
            markdown_out=markdown_out,
        )
        self.assertEqual(self.read_snapshot(json_out).json(), report)
        self.assertTrue(markdown_out.read_text(encoding="ascii").strip())
        self.assertEqual(set(report["editions"]), set(EDITION_PDFS))
        self.assertEqual(report["verified"], len(expected))
        self.assertEqual(report["total"], len(expected))
        counters = ("needs_fix", "pending", "carried", "invalidated", "open_findings")
        for counter in counters:
            self.assertEqual(report[counter], 0, counter)
        for edition, values in PAGES.items():
            edition_report = report["editions"][edition]
            self.assertEqual(edition_report["total"], len(values))
            self.assertEqual(edition_report["verified"], len(values))
        self.assert_release(self.inventory, manifest, complete, "pass")

        matrix_out = self.root / "w08_page_coverage_matrix.json"
        export_res = self.run_cli(
            "export-matrix",
            self.inventory,
            manifest=manifest,
            state=complete,
            output=matrix_out,
        )
        self.assert_ok(export_res)
        exported_snap = self.read_snapshot(matrix_out)
        exported = exported_snap.json()
        self.assertEqual(exported["schema_version"], "1.0")
        self.assertEqual(exported["workflow"], "W08")
        self.assertEqual(exported["manifest_sha256"], manifest.digest)
        self.assertEqual(exported["state_sha256"], complete.digest)
        self.assertEqual(set(exported["editions"]), set(EDITION_PDFS))
        required_row_fields = {
            "edition",
            "page_number",
            "pdf_sha256",
            "rendered_page_sha256",
            "inspection_mode",
            "reviewer_id",
            "reviewer_model",
            "review_status",
            "findings",
            "verification_evidence",
        }
        for edition, values in PAGES.items():
            ed_block = exported["editions"][edition]
            self.assertEqual(ed_block["page_count"], len(values))
            self.assertEqual(len(ed_block["pages"]), len(values))
            for row in ed_block["pages"]:
                self.assertTrue(required_row_fields <= set(row.keys()))
                self.assertEqual(row["inspection_mode"], "direct_page_image")
                self.assertEqual(row["review_status"], "verified")

        # export-matrix refuses to clobber an existing output path or incomplete state.
        self.assert_invalid(
            self.run_cli(
                "export-matrix",
                self.inventory,
                manifest=manifest,
                state=complete,
                output=matrix_out,
            )
        )
        pending_matrix_out = self.root / "pending-matrix.json"
        self.assert_invalid(
            self.run_cli(
                "export-matrix",
                self.inventory,
                manifest=manifest,
                state=state,
                output=pending_matrix_out,
            ),
            pending_matrix_out,
        )

    def test_manifest_accepts_poppler_zero_padding(self) -> None:
        values = tuple(range(1, 11))
        inventory = self.make_inventory("padded", {**PAGES, "band1": values})
        manifest = self.manifest(inventory, "padded")
        entries = manifest.json()["editions"]["band1"]["pages"]
        self.assertEqual(
            [row["path"] for row in entries],
            [f"band1/page-{page:02d}.png" for page in range(1, 11)],
        )
        state, _ = self.plan(inventory, manifest, "padded")
        self.assertEqual(self.report(inventory, manifest, state)["pending"], 13)

    def test_render_manifest_rejects_bad_inventory(self) -> None:
        cases = (
            "missing", "extra", "numeric-alias", "invalid-name", "wrong-padding",
            "symlink", "bad-png",
        )
        for case in cases:
            with self.subTest(case=case):
                inventory = self.make_inventory(case, PAGES)
                folder = inventory.render_root / "band1"
                first = folder / "page-1.png"
                if case == "missing":
                    first.unlink()
                elif case == "extra":
                    (folder / "page-7.png").write_bytes(pixel_png(1))
                elif case == "numeric-alias":
                    (folder / "page-01.png").write_bytes(first.read_bytes())
                elif case == "invalid-name":
                    first.rename(folder / "page-+1.png")
                elif case == "wrong-padding":
                    first.rename(folder / "page-01.png")
                elif case == "bad-png":
                    # Remove the terminal chunk from an otherwise valid fixture PNG.
                    first.write_bytes(pixel_png(11)[:-12])
                else:
                    target = self.root / "target.png"
                    first.rename(target)
                    first.symlink_to(target)
                output = self.root / f"{case}-manifest.json"
                result = self.run_cli("render-manifest", inventory, output=output)
                self.assert_invalid(result, output)

    def test_planning_rechecks_current_pngs_and_pdfs(self) -> None:
        for case in ("missing-png", "changed-png", "changed-pdf"):
            with self.subTest(case=case):
                inventory = self.make_inventory(case, PAGES)
                manifest = self.manifest(inventory, case)
                first = inventory.render_root / "band1" / "page-1.png"
                if case == "missing-png":
                    first.unlink()
                elif case == "changed-png":
                    first.write_bytes(pixel_png(200))
                else:
                    inventory.pdf("band1").write_bytes(blank_pdf(6, "changed"))
                state_out = self.root / "rejected-state.json"
                shards_out = self.root / "rejected-shards.json"
                result = self.run_cli(
                    "plan-shards", inventory, manifest=manifest,
                    state_out=state_out, shards_out=shards_out,
                )
                self.assert_invalid(result, state_out, shards_out)
                self.assertEqual(manifest.path.read_bytes(), manifest.data)

    def test_local_manifest_digest_cannot_replace_coordinator_digest(self) -> None:
        original = self.manifest(self.inventory, "original")
        self.inventory.pdf("band1").write_bytes(blank_pdf(6, "second-fixture"))
        candidate = self.manifest(self.inventory, "candidate")
        self.assertNotEqual(original.digest, candidate.digest)
        self.plan(self.inventory, candidate, "candidate")
        candidate.path.with_suffix(".sha256").write_text(
            candidate.digest + "\n", encoding="ascii"
        )
        state_out = self.root / "rejected-state.json"
        shards_out = self.root / "rejected-shards.json"
        result = self.run_cli(
            "plan-shards", self.inventory,
            manifest=candidate.path, manifest_sha256=original.digest,
            state_out=state_out, shards_out=shards_out,
        )
        self.assert_invalid(result, state_out, shards_out)

    def test_ingest_checks_each_sealed_snapshot_digest(self) -> None:
        manifest, state, shards = self.initial_plan()
        shard = shards.json()["shards"][0]
        batch = self.seal_json("batch", self.batch_document(manifest, shard))
        sealed = {
            "manifest": manifest, "state": state, "shards": shards, "batch": batch
        }
        output = self.root / "rejected-state.json"
        for name, snapshot in sealed.items():
            with self.subTest(snapshot=name):
                arguments = {
                    **sealed, name: snapshot.path, f"{name}_sha256": "0" * 64
                }
                result = self.run_cli(
                    "ingest-batch", self.inventory, state_out=output, **arguments
                )
                self.assert_invalid(result, output)
                self.assertEqual(state.path.read_bytes(), state.data)

    def test_ingest_rejects_invalid_rows_and_preserves_previous_state(self) -> None:
        manifest, state, shards = self.initial_plan()
        shard = next(
            item for item in shards.json()["shards"] if item["edition"] == "band1"
        )
        output = self.root / "rejected-state.json"
        open_finding = {
            "finding_id": "fixture-open", "severity": "P2", "status": "open"
        }
        invalid_rows = {
            "non-direct": {"inspection_mode": "text_only"},
            "stale-pdf": {"pdf_sha256": "a" * 64},
            "wrong-render": {"rendered_page_sha256": "b" * 64},
            "wrong-edition": {"edition": "band2"},
            "missing-reviewer": {"reviewer_id": ""},
            "short-evidence": {"verification_evidence": "short"},
            "unknown-key": {"unexpected": True},
            "invalid-status": {"review_status": "pass"},
            "verified-with-open-finding": {"findings": [open_finding]},
            "unproved-closure": {"findings": [{**open_finding, "status": "verified"}]},
            "invalid-severity": {
                "review_status": "needs_fix",
                "findings": [{**open_finding, "severity": "P4"}],
            },
            "duplicate-findings": {
                "review_status": "needs_fix", "findings": [open_finding, open_finding],
            },
        }
        for case in (*invalid_rows, "duplicate-row", "omitted-page", "extra-page"):
            with self.subTest(case=case):
                document = self.batch_document(manifest, shard)
                rows = document["pages"]
                self.assertEqual(len(rows), 2)
                if case in invalid_rows:
                    rows[1].update(invalid_rows[case])
                elif case == "duplicate-row":
                    rows[1] = rows[0].copy()
                elif case == "omitted-page":
                    rows.pop()
                else:
                    rows.append({**rows[1], "page_number": 99})
                batch = self.seal_json(case, document)
                result = self.run_cli(
                    "ingest-batch", self.inventory,
                    manifest=manifest, state=state, shards=shards, batch=batch,
                    state_out=output,
                )
                self.assert_invalid(result, output)
                self.assertEqual(state.path.read_bytes(), state.data)

        output.write_bytes(state.data)
        invalid_batch = self.seal_json("atomic-existing", {"schema_version": 1})
        self.assert_invalid(
            self.run_cli(
                "ingest-batch", self.inventory,
                manifest=manifest, state=state, shards=shards, batch=invalid_batch,
                state_out=output,
            )
        )
        self.assertEqual(output.read_bytes(), state.data)

    def test_ingest_rejects_conflicting_replay_and_an_output_alias(self) -> None:
        manifest, state, shards = self.initial_plan()
        shard = shards.json()["shards"][0]
        document = self.batch_document(manifest, shard)
        batch = self.seal_json("batch", document)
        self.assert_invalid(
            self.run_cli(
                "ingest-batch", self.inventory,
                manifest=manifest, state=state, shards=shards, batch=batch,
                state_out=state.path,
            )
        )
        self.assertEqual(state.path.read_bytes(), state.data)

        reviewed = self.ingest(
            self.inventory, manifest, state, shards, batch, self.root / "reviewed.json"
        )
        report = self.report(self.inventory, manifest, reviewed)
        self.assertEqual(report["verified"], len(shard["page_numbers"]))
        self.assertGreater(report["pending"], 0)
        document["pages"][0]["reviewer_id"] = "other-fixture-reviewer"
        conflict = self.seal_json("conflict", document)
        output = self.root / "rejected-state.json"
        self.assert_invalid(
            self.run_cli(
                "ingest-batch", self.inventory,
                manifest=manifest, state=reviewed, shards=shards, batch=conflict,
                state_out=output,
            ),
            output,
        )
        self.assertEqual(reviewed.path.read_bytes(), reviewed.data)

    def test_reports_and_ingest_recheck_live_inventory(self) -> None:
        manifest, state, shards = self.initial_plan()
        shard = shards.json()["shards"][0]
        batch = self.seal_json("batch", self.batch_document(manifest, shard))
        complete = self.review_all(self.inventory, manifest, state, shards, "verified")
        changed_page = self.inventory.render_root / "band1" / "page-1.png"
        changed_page.write_bytes(pixel_png(200))
        state_out = self.root / "rejected-state.json"
        json_out = self.root / "report.json"
        markdown_out = self.root / "report.md"
        self.assert_invalid(
            self.run_cli(
                "ingest-batch", self.inventory,
                manifest=manifest, state=state, shards=shards, batch=batch,
                state_out=state_out,
            ),
            state_out,
        )
        self.assert_invalid(
            self.run_cli(
                "status-report", self.inventory, manifest=manifest, state=complete,
                json_out=json_out, markdown_out=markdown_out,
            ),
            json_out, markdown_out,
        )
        result = self.run_cli(
            "validate-release", self.inventory, manifest=manifest, state=complete
        )
        self.assert_invalid(result)

    def test_carry_rebinds_same_page_and_replans_changes_or_moves(self) -> None:
        manifest, state, shards = self.initial_plan()
        complete = self.review_all(self.inventory, manifest, state, shards, "verified")
        values = (11, 77, 88, 22, 55, 66)
        revised = self.make_inventory("revised", {**PAGES, "band1": values})
        revised_manifest = self.manifest(revised, "revised")
        new_state, new_shards = self.plan(
            revised,
            revised_manifest,
            "revised",
            old_manifest=manifest,
            old_state=complete,
        )

        before = complete.json()["editions"]["band1"]["pages"]
        after = new_state.json()["editions"]["band1"]["pages"]
        for index in (0, 4, 5):
            self.assertEqual(after[index]["review_status"], "verified")
            self.assertNotEqual(after[index]["pdf_sha256"], before[index]["pdf_sha256"])
            self.assertEqual(
                after[index]["pdf_sha256"], sha256(revised.pdf("band1").read_bytes())
            )
            for key in (
                "rendered_page_sha256",
                "inspection_mode",
                "reviewer_id",
                "reviewer_model",
                "verification_evidence",
            ):
                self.assertEqual(after[index][key], before[index][key])
        self.assertEqual(
            before[1]["rendered_page_sha256"],
            revised_manifest.json()["editions"]["band1"]["pages"][3][
                "rendered_page_sha256"
            ],
        )
        self.assertEqual(
            [row["review_status"] for row in after[1:4]], ["pending"] * 3
        )
        self.assertCountEqual(
            [
                (shard["edition"], page)
                for shard in new_shards.json()["shards"]
                for page in shard["page_numbers"]
            ],
            [("band1", 2), ("band1", 3), ("band1", 4)],
        )
        report = self.report(revised, revised_manifest, new_state)
        self.assertEqual(report["verified"], 6)
        self.assertEqual(report["carried"], 6)
        self.assertEqual(report["pending"], 3)
        self.assertEqual(report["invalidated"], 3)
        checked = self.review_all(
            revised, revised_manifest, new_state, new_shards, "rechecked"
        )
        self.assert_release(revised, revised_manifest, checked, "pass")

    def test_changed_pdf_invalidates_ambiguous_repeated_render_hashes(self) -> None:
        previous = self.make_inventory(
            "repeated-before", {**PAGES, "band1": (11, 11, 33, 44, 55, 66)}
        )
        manifest = self.manifest(previous, "repeated-before")
        state, shards = self.plan(previous, manifest, "repeated-before")
        complete = self.review_all(previous, manifest, state, shards, "verified")
        unchanged, no_shards = self.plan(
            previous, manifest, "unchanged", old_manifest=manifest, old_state=complete
        )
        self.assertEqual(no_shards.json()["shards"], [])
        self.assert_release(previous, manifest, unchanged, "pass")

        revised = self.make_inventory(
            "repeated-after", {**PAGES, "band1": (11, 22, 33, 33, 55, 66)}
        )
        revised_manifest = self.manifest(revised, "repeated-after")
        next_state, next_shards = self.plan(
            revised, revised_manifest, "repeated-after",
            old_manifest=manifest, old_state=complete,
        )
        rows = next_state.json()["editions"]["band1"]["pages"]
        self.assertEqual(
            [row["review_status"] for row in rows],
            ["pending", "pending", "pending", "pending", "verified", "verified"],
        )
        self.assertCountEqual(
            [
                (shard["edition"], page)
                for shard in next_shards.json()["shards"]
                for page in shard["page_numbers"]
            ],
            [("band1", number) for number in range(1, 5)],
        )

    def test_carry_requires_trusted_old_snapshot_pair_and_same_renderer(self) -> None:
        manifest, state, shards = self.initial_plan()
        complete = self.review_all(self.inventory, manifest, state, shards, "verified")
        self.install_tool("pdftoppm", PDFTOPPM.format(version="24.03.0"))
        revised_manifest = self.manifest(self.inventory, "new-version")
        state_out = self.root / "rejected-state.json"
        shards_out = self.root / "rejected-shards.json"
        for old in (
            {"old_manifest": manifest},
            {
                "old_manifest": manifest,
                "old_state": complete.path,
                "old_state_sha256": state.digest,
            },
            {"old_manifest": revised_manifest, "old_state": complete},
        ):
            with self.subTest(options=old.keys()):
                self.assert_invalid(
                    self.run_cli(
                        "plan-shards", self.inventory, manifest=revised_manifest,
                        state_out=state_out, shards_out=shards_out, **old,
                    ),
                    state_out, shards_out,
                )

        revised_state, _ = self.plan(
            self.inventory, revised_manifest, "new-version",
            old_manifest=manifest, old_state=complete,
        )
        report = self.report(self.inventory, revised_manifest, revised_state)
        self.assertEqual(report["carried"], 0)
        self.assertEqual(report["pending"], report["total"])

    def test_prior_findings_survive_changed_and_removed_pages(self) -> None:
        manifest, state, shards = self.initial_plan()
        findings = {
            page: {
                "finding_id": f"fixture-prior-{page}",
                "severity": "P2",
                "status": "open",
            }
            for page in (4, 5, 6)
        }
        reviewed = self.review_all(
            self.inventory, manifest, state, shards, "fix-needed",
            {
                ("band1", page): {"review_status": "needs_fix", "findings": [finding]}
                for page, finding in findings.items()
            },
        )
        initial = self.report(self.inventory, manifest, reviewed)
        self.assertEqual(initial["pending"], 0)
        self.assertEqual(initial["needs_fix"], 3)
        self.assertEqual(initial["open_findings"], 3)
        self.assert_release(self.inventory, manifest, reviewed, "fail")

        revised = self.make_inventory(
            "with-prior-work", {**PAGES, "band1": (11, 22, 33, 44, 77)}
        )
        revised_manifest = self.manifest(revised, "with-prior-work")
        next_state, next_shards = self.plan(
            revised, revised_manifest, "with-prior-work",
            old_manifest=manifest, old_state=reviewed,
        )
        data = next_state.json()
        rows = data["editions"]["band1"]["pages"]
        for number in (4, 5):
            self.assertNotEqual(rows[number - 1]["review_status"], "verified")
        ledger = json.dumps(data["prior_findings"])
        for finding in findings.values():
            self.assertIn(json.dumps(finding["finding_id"]), ledger)
        report = self.report(revised, revised_manifest, next_state)
        self.assertEqual(report["open_findings"], 3)
        self.assert_release(revised, revised_manifest, next_state, "fail")

        shard, = next_shards.json()["shards"]
        self.assertEqual(shard["edition"], "band1")
        self.assertEqual(shard["page_numbers"], [4, 5])
        document = self.batch_document(revised_manifest, shard)
        batch = self.seal_json("omitted-prior-finding", document)
        output = self.root / "omitted-prior-next.json"
        result = self.run_cli(
            "ingest-batch", revised,
            manifest=revised_manifest, state=next_state, shards=next_shards,
            batch=batch, state_out=output,
        )
        if result.returncode:
            self.assert_invalid(result, output)
        else:
            after = self.read_snapshot(output)
            report = self.report(revised, revised_manifest, after)
            self.assertEqual(report["open_findings"], 3)
            self.assert_release(revised, revised_manifest, after, "fail")
        self.assertEqual(next_state.path.read_bytes(), next_state.data)

        for row in document["pages"]:
            row["findings"] = [{
                **findings[row["page_number"]],
                "status": "verified",
                "verification_evidence": "Fixture evidence for closing the finding.",
            }]
        closure = self.seal_json("explicit-closure", document)
        after = self.ingest(
            revised, revised_manifest, next_state, next_shards,
            closure, self.root / "explicit-closure-next.json",
        )
        final = self.report(revised, revised_manifest, after)
        self.assertEqual(final["pending"], 0)
        self.assertEqual(final["verified"], final["total"])
        self.assertEqual(final["open_findings"], 1)
        self.assert_release(revised, revised_manifest, after, "fail")

        blocked_matrix = self.root / "blocked-prior-matrix.json"
        self.assert_invalid(
            self.run_cli(
                "export-matrix",
                revised,
                manifest=revised_manifest,
                state=after,
                output=blocked_matrix,
            ),
            blocked_matrix,
        )

    def test_export_matrix_handoff_to_gdid08_with_real_pdftoppm(self) -> None:
        real_pdftoppm = shutil.which("pdftoppm")
        real_pdfinfo = shutil.which("pdfinfo")
        if not real_pdftoppm or not real_pdfinfo:
            self.skipTest("pdftoppm/pdfinfo not installed")

        real_root = self.root / "real-handoff"
        pdf_dir = real_root / "pdfs"
        render_root = real_root / "renders"
        sdir = real_root / "state"
        (sdir / "coverage").mkdir(parents=True)
        (sdir / "reviews").mkdir(parents=True)
        (sdir / "reviews" / "pdf_visual_pass.json").write_text(
            json.dumps({"status": "pass"}), encoding="ascii"
        )
        pdf_dir.mkdir(parents=True)
        for edition, filename in EDITION_PDFS.items():
            pdf_path = pdf_dir / filename
            pdf_path.write_bytes(blank_pdf(2, f"real-{edition}"))
            ed_render = render_root / edition
            ed_render.mkdir(parents=True)
            subprocess.run(
                [real_pdftoppm, "-png", "-r", "96", str(pdf_path), str(ed_render / "page")],
                capture_output=True,
                check=True,
                timeout=30,
            )

        real_env = {
            "HOME": str(self.root),
            "PATH": os.path.dirname(real_pdftoppm) + os.pathsep + os.path.dirname(real_pdfinfo),
            "TMPDIR": str(self.root),
            "LC_ALL": "C",
            "TZ": "UTC",
        }
        real_inv = Inventory(pdf_dir, render_root)

        def run_real_cli(cmd_name: str, **options: object) -> subprocess.CompletedProcess[str]:
            argv = [
                sys.executable, "-I", "-B", str(CLI), cmd_name,
                "--pdf-dir", str(pdf_dir), "--render-root", str(render_root),
            ]
            for name, value in options.items():
                flag = "--" + name.replace("_", "-")
                if isinstance(value, Snapshot):
                    argv.extend((flag, str(value.path), flag + "-sha256", value.digest))
                else:
                    argv.extend((flag, str(value)))
            return subprocess.run(
                argv, cwd=self.root, env=real_env, capture_output=True,
                text=True, encoding="utf-8", timeout=30, check=False,
            )

        manifest_path = real_root / "manifest.json"
        self.assert_ok(run_real_cli("render-manifest", output=manifest_path))
        manifest = self.read_snapshot(manifest_path)

        state_path = real_root / "state0.json"
        shards_path = real_root / "shards.json"
        self.assert_ok(
            run_real_cli(
                "plan-shards", manifest=manifest,
                state_out=state_path, shards_out=shards_path, batch_size=2,
            )
        )
        state = self.read_snapshot(state_path)
        shards = self.read_snapshot(shards_path)

        for idx, shard in enumerate(shards.json()["shards"]):
            batch = self.seal_json(f"real-batch-{idx}", self.batch_document(manifest, shard))
            next_state = real_root / f"state-{idx + 1}.json"
            self.assert_ok(
                run_real_cli(
                    "ingest-batch", manifest=manifest, state=state,
                    shards=shards, batch=batch, state_out=next_state,
                )
            )
            state = self.read_snapshot(next_state)

        matrix_path = sdir / "coverage" / "w08_page_coverage_matrix.json"
        self.assert_ok(
            run_real_cli(
                "export-matrix", manifest=manifest, state=state, output=matrix_path,
            )
        )

        def run_real_rerender(cmd: list[str], **kwargs: object) -> dict[str, object]:
            proc = subprocess.run(
                cmd, cwd=kwargs["cwd"], timeout=kwargs["timeout_s"],
                capture_output=True, text=True, check=False,
            )
            return {"returncode": proc.returncode, "stderr": proc.stderr}

        with (
            mock.patch.object(common, "run_serialized_command", side_effect=run_real_rerender),
            mock.patch.object(common, "check_admission", return_value={"admitted": True}),
        ):
            direct = w08_pdf_page_audit.validate_w08_coverage_matrix(
                matrix_path,
                pdf_dir=pdf_dir,
                render_root=render_root,
                require_100_percent=True,
            )
            self.assertEqual(direct["status"], "pass", direct)
            self.assertEqual(direct["render_provenance"], "verified")
            g8 = run_didactic_gates.evaluate_gate(
                "G-DID-08",
                root=REPO_ROOT,
                state_dir=sdir,
                pdf_dir=pdf_dir,
                w08_matrix_path=matrix_path,
                render_root=render_root,
                dry_run=False,
            )
        self.assertEqual(g8["status"], "PASS", g8)
        mat_check = g8["checks"]["w08_coverage_matrix"]
        self.assertEqual(mat_check["render_provenance"], "verified")
        self.assertEqual(mat_check["renderer"], "pdftoppm")
        self.assertTrue(mat_check["renderer_version"])
        self.assertEqual(mat_check["render_dpi"], 96)
        self.assertEqual(mat_check["coverage_pct"], 100.0)
        self.assertEqual(real_inv.pdf("band1"), pdf_dir / EDITION_PDFS["band1"])


if __name__ == "__main__":
    unittest.main()
