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
from copy import deepcopy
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
            if name == "cloud_parts":
                for part in value:
                    argv.extend(("--cloud-part", str(part.path), part.digest))
            elif isinstance(value, Snapshot):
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

    def manifest(self, inventory: Inventory, label: str, **options: Snapshot) -> Snapshot:
        output = self.root / f"{label}-manifest.json"
        result = self.run_cli("render-manifest", inventory, output=output, **options)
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

    def batch_approval(
        self, manifest: Snapshot, state: Snapshot, shards: Snapshot, batch: Snapshot,
        **overrides: object,
    ) -> Snapshot:
        document = batch.json()
        shard_id = document["shard_id"]
        shard = next(item for item in shards.json()["shards"] if item["shard_id"] == shard_id)
        assigned = document.get("cloud_source", {}).get("assignment", {})
        return self.seal_json(f"{batch.path.stem}-ingest-approval", {
            "schema_version": 1, "approved": True,
            "manifest_sha256": manifest.digest, "state_sha256": state.digest,
            "shards_sha256": shards.digest, "batch_sha256": batch.digest,
            "shard_id": shard_id,
            "reviewer_id": assigned.get("reviewer_id", f"fixture-reviewer-{shard['edition']}"),
            "reviewer_model": assigned.get("reviewer_model", "fixture-reviewer-model"),
            **overrides,
        })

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
                batch_approval=self.batch_approval(manifest, state, shards, batch),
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
        self.assertEqual(data["render_provenance"], {"kind": "unverified_import"})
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

    def producer_receipt(self, imported: Snapshot, label: str, version: str) -> Snapshot:
        document = imported.json()
        document.pop("render_provenance")
        document["renderer"]["version"] = version
        return self.seal_json(f"{label}-producer-receipt", document)

    def test_producer_receipt_requires_exact_ordered_inventory_and_an_external_pin(self) -> None:
        imported = self.manifest(self.inventory, "imported")
        receipt = self.producer_receipt(imported, "approved", "22.12.0")
        pinned = self.manifest(self.inventory, "pinned", producer_receipt=receipt)
        self.assertEqual(pinned.json()["editions"], imported.json()["editions"])
        self.assertEqual(pinned.json()["renderer"], receipt.json()["renderer"])
        self.assertEqual(pinned.json()["render_provenance"], {
            "kind": "coordinator_pinned_producer_receipt", "receipt_sha256": receipt.digest,
        })
        self.install_tool("pdftoppm", "raise SystemExit('no local version needed for a pinned receipt')")
        self.assertEqual(self.manifest(self.inventory, "no-probe", producer_receipt=receipt).data, pinned.data)
        self.plan(self.inventory, pinned, "validated")

        output = self.root / "rejected-manifest.json"
        out_of_order = receipt.json()
        out_of_order["editions"]["band1"]["pages"].reverse()
        wrong_profile = receipt.json()
        wrong_profile["renderer"]["dpi"] = 300
        for opts, message in (
            ({"producer_receipt": receipt.path}, "all-or-none"),
            ({"producer_receipt_sha256": receipt.digest}, "all-or-none"),
            ({"producer_receipt": receipt.path, "producer_receipt_sha256": "0" * 64}, "trusted digest"),
            ({"producer_receipt": self.seal_json("reordered", out_of_order)}, "page order mismatch"),
            ({"producer_receipt": self.seal_json("wrong-profile", wrong_profile)}, "renderer configuration"),
        ):
            result = self.run_cli("render-manifest", self.inventory, output=output, **opts)
            self.assert_invalid(result, output)
            self.assertIn(message, result.stderr)
        png = self.inventory.render_root / "band1" / "page-1.png"
        png.write_bytes(pixel_png(211))
        result = self.run_cli("render-manifest", self.inventory, output=output, producer_receipt=receipt)
        self.assert_invalid(result, output)
        self.assertIn("PNG digest", result.stderr)
        png.write_bytes(pixel_png(PAGES["band1"][0]))
        self.inventory.pdf("band1").write_bytes(blank_pdf(len(PAGES["band1"]), "new-fixture"))
        result = self.run_cli("render-manifest", self.inventory, output=output, producer_receipt=receipt)
        self.assert_invalid(result, output)
        self.assertIn("PDF digest", result.stderr)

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
            "manifest": manifest, "state": state, "shards": shards, "batch": batch,
            "batch_approval": self.batch_approval(manifest, state, shards, batch),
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

    def test_ingest_requires_separate_current_approval_for_plain_and_cloud(self) -> None:
        manifest, state, shards = self.initial_plan()
        first, second, *_ = shards.json()["shards"]
        native = self.seal_json("native-candidate", self.batch_document(manifest, first))
        assignment, receipts = self.cloud_receipts(manifest, shards, replacement=True)
        normalized = self.root / "cloud-candidate.json"
        self.assert_ok(self.run_cli(
            "normalize-cloud-shards", self.inventory, manifest=manifest, state=state, shards=shards,
            cloud_assignment=self.seal_json("cloud-assignment", assignment),
            cloud_parts=[self.seal_json(f"cloud-receipt-{n}", part) for n, part in enumerate(receipts)],
            output=normalized,
        ))
        cloud = self.read_snapshot(normalized)
        other = self.seal_json("other-approved", self.batch_document(manifest, second))
        newer = self.ingest(self.inventory, manifest, state, shards, other, self.root / "later-state.json")
        for name, batch in (("native", native), ("cloud", cloud)):
            with self.subTest(batch=name):
                approval = self.batch_approval(manifest, state, shards, batch)
                output = self.root / f"{name}-not-approved.json"
                base = dict(manifest=manifest, state=state, shards=shards, batch=batch, state_out=output)

                def reject(message, **overrides):
                    result = self.run_cli("ingest-batch", self.inventory, **{**base, **overrides})
                    self.assert_invalid(result, output)
                    self.assertIn(message, result.stderr)

                reject("--batch-approval")
                reject("--batch-approval-sha256", batch_approval=approval.path)
                reject("trusted digest", batch_approval=approval.path, batch_approval_sha256=batch.digest)
                reject("state_sha256 mismatch", batch_approval=approval, state=newer)
                for key, value, expected in (
                    ("approved", False, "explicit coordinator approval required"),
                    ("batch_sha256", other.digest, "batch_sha256 mismatch"),
                    ("manifest_sha256", "0" * 64, "manifest_sha256 mismatch"),
                    ("shards_sha256", "0" * 64, "shards_sha256 mismatch"),
                    ("shard_id", second["shard_id"], "shard ID mismatch"),
                    ("reviewer_id", "another-assigned-fixture", "reviewer ID or model mismatch"),
                    ("reviewer_model", "another-fixture-model", "reviewer ID or model mismatch"),
                ):
                    rejected = self.seal_json(f"{name}-wrong-{key}", {**approval.json(), key: value})
                    reject(expected, batch_approval=rejected)
                self.ingest(self.inventory, manifest, state, shards, batch, self.root / f"{name}-accepted.json")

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
            "native-polish": {
                "review_status": "needs_fix",
                "findings": [{**open_finding, "severity": "Polish"}],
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
                    batch_approval=self.batch_approval(manifest, state, shards, batch),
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
                batch_approval=self.batch_approval(manifest, state, shards, batch),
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
        output = self.root / "rejected-state.json"
        result = self.run_cli(
            "ingest-batch", self.inventory,
            manifest=manifest, state=reviewed, shards=shards, batch=batch,
            batch_approval=self.batch_approval(manifest, reviewed, shards, batch),
            state_out=output,
        )
        self.assert_invalid(result, output)
        self.assertIn("shard was already ingested", result.stderr)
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
                batch_approval=self.batch_approval(manifest, state, shards, batch),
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

    def test_carry_accepts_legacy_manifest_and_ignores_local_version_changes(self) -> None:
        imported = self.manifest(self.inventory, "before")
        legacy = imported.json()
        legacy.pop("render_provenance")
        manifest = self.seal_json("legacy-manifest", legacy)
        state, shards = self.plan(self.inventory, manifest, "legacy")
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
        self.assertEqual(report["carried"], report["total"])
        self.assertEqual(report["pending"], 0)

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
            batch=batch, batch_approval=self.batch_approval(revised_manifest, next_state, next_shards, batch),
            state_out=output,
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

    def test_prior_finding_can_persist_move_close_and_recur_without_losing_history(self) -> None:
        manifest, state, shards = self.initial_plan()
        finding = {"finding_id": "fixture-recurrence", "severity": "P1", "status": "open",
                   "description": "Original observation."}
        original = self.review_all(self.inventory, manifest, state, shards, "recurrence-original", {
            ("band1", 2): {"review_status": "needs_fix", "findings": [finding]},
        })

        def cycle(label, anchor, observed, page_updates):
            inventory, new_manifest = anchor
            prior_manifest, prior_state = observed
            planned, plan_shards = self.plan(inventory, new_manifest, label, old_manifest=prior_manifest, old_state=prior_state)
            return self.review_all(inventory, new_manifest, planned, plan_shards, label, page_updates)

        def open_on(page):
            return {("band1", page): {"review_status": "needs_fix", "findings": [{
                **finding, "verification_evidence": f"Direct fixture observation at physical page {page}.",
            }]}}

        first = self.inventory, manifest
        persisted = cycle("persistent", first, (manifest, original), open_on(2))
        prior, = persisted.json()["prior_findings"]
        origin = prior["origin_evidence"]
        self.assertEqual(origin["page_number"], 2)
        self.assertEqual(origin["finding"], finding)
        self.assertEqual(self.report(*first, persisted)["open_findings"], 1)

        changed = self.make_inventory("moved-finding", {**PAGES, "band1": (11, 22, 99, 44, 55, 66)})
        changed_manifest = self.manifest(changed, "moved-finding")
        second = changed, changed_manifest
        moved = cycle("moved", second, (manifest, persisted), open_on(3))
        item, = moved.json()["prior_findings"]
        self.assertEqual(item["origin_evidence"], origin)
        self.assertEqual([e["page_number"] for e in item["history"]], [2, 3])
        self.assertEqual(self.report(*second, moved)["open_findings"], 1)

        # Omission from a later all-verified review cannot close the obligation.
        omitted = cycle("omitted-recurrence", second, (changed_manifest, moved), {})
        counts = self.report(*second, omitted)
        self.assertEqual(counts["verified"], counts["total"])
        self.assertEqual(counts["open_findings"], 1)
        self.assert_release(*second, omitted, "fail")
        self.assertEqual(omitted.json()["prior_findings"][0]["history"], item["history"])

        closure = {**finding, "status": "verified", "verification_evidence": "Independently confirmed fixture correction."}
        closed = cycle("closed-recurrence", second, (changed_manifest, omitted), {("band1", 3): {"findings": [closure]}})
        self.assert_release(*second, closed, "pass")
        closed_history = closed.json()["prior_findings"][0]["history"]
        self.assertEqual(closed_history[-1]["finding"], closure)

        # Original v1 state had only the original location and a closure, not
        # parent state or observation history. Keep that closure across replan.
        legacy = closed.json()
        del legacy["previous_state_sha256"]
        for key in ("history", "origin_evidence"):
            del legacy["prior_findings"][0][key]
        legacy_state = self.seal_json("legacy-closed", legacy)
        self.assert_release(*second, legacy_state, "pass")
        migrated = cycle("migrated-legacy", second, (changed_manifest, legacy_state), {})
        self.assert_release(*second, migrated, "pass")
        self.assertEqual(migrated.json()["prior_findings"][0]["legacy_closure"], legacy["prior_findings"][0]["closure"])

        relocated = self.make_inventory("reopened-finding", {**PAGES, "band1": (11, 22, 99, 84, 55, 66)})
        relocated_manifest = self.manifest(relocated, "reopened-finding")
        third = relocated, relocated_manifest
        reopened = cycle("reopened", third, (changed_manifest, closed), open_on(4))
        self.assertEqual(self.report(*third, reopened)["open_findings"], 1)
        self.assert_release(*third, reopened, "fail")
        document = reopened.json()
        record, = document["prior_findings"]
        self.assertIsNone(record["closure"])
        self.assertEqual(record["origin_evidence"], origin)
        self.assertEqual(record["history"][:-1], closed_history)
        event = record["history"][-1]
        pages = document["editions"]["band1"]["pages"]
        self.assertFalse(pages[2]["findings"], "the carried closure must not duplicate the logical ID")
        self.assertEqual(pages[2]["review_status"], "verified")
        self.assertEqual(event["finding"], pages[3]["findings"][0])
        self.assertEqual(event["manifest_sha256"], relocated_manifest.digest)
        self.assertEqual(event["previous_state_sha256"], closed.digest)
        for key in ("pdf_sha256", "rendered_page_sha256", "reviewer_id", "reviewer_model"):
            self.assertEqual(event[key], pages[3][key])
        matrix = self.root / "reopened-matrix.json"
        self.assert_invalid(self.run_cli(
            "export-matrix", relocated, manifest=relocated_manifest, state=reopened, output=matrix,
        ), matrix)

        for label in ("reviewer", "missing-row", "wrong-context", "forged-closure", "wrong-id", "wrong-severity"):
            with self.subTest(label=label):
                edited = deepcopy(document)
                bad = edited["prior_findings"][0]
                last = bad["history"][-1]
                if label == "reviewer":
                    last["reviewer_id"] = "not-the-page-reviewer"
                elif label == "missing-row":
                    edited["editions"]["band1"]["pages"][3].update(review_status="verified", findings=[])
                elif label == "wrong-context":
                    last["manifest_sha256"] = "f" * 64
                elif label == "forged-closure":
                    bad["closure"] = closed.json()["prior_findings"][0]["closure"]
                else:
                    last["finding"]["finding_id" if label == "wrong-id" else "severity"] = "P3"
                self.assert_invalid(self.run_cli(
                    "status-report", relocated, manifest=relocated_manifest, state=self.seal_json(label, edited),
                ))

        closed_again = cycle("closed-again", third, (relocated_manifest, reopened), {("band1", 4): {"findings": [closure]}})
        after_carry = cycle("carry-reclosed", third, (relocated_manifest, closed_again), {})
        self.assert_release(*third, after_carry, "pass")
        self.assertEqual(after_carry.json()["prior_findings"], closed_again.json()["prior_findings"])

    def cloud_receipts(self, manifest: Snapshot, shards: Snapshot, *, replacement: bool = False) -> tuple:
        shard = shards.json()["shards"][0]
        rows = self.batch_document(manifest, shard)["pages"]
        owner = "fixture-owner"
        if replacement:
            for row in rows:
                row["reviewer_id"] = owner
        assignment = {
            "schema_version": 1, "task_id": "fixture-board-task", "cloud_shard_id": "fixture-remote-shard",
            "assignment_comment_id": 101, "pipeline_shard_id": shard["shard_id"],
            "commit_sha": "a" * 40, "run_id": 102, "artifact_id": 103, "owner": owner,
            "reviewer_id": rows[0]["reviewer_id"], "reviewer_model": rows[0]["reviewer_model"],
        }
        header = {key: assignment[key] for key in (
            "task_id", "assignment_comment_id", "commit_sha", "run_id", "artifact_id", "owner",
        )}
        header.update({
            "shard_id": assignment["cloud_shard_id"], "status": "candidate", "edition": shard["edition"],
            "pdf_sha256": shard["pdf_sha256"], "poppler_version": "25.09.0", "dpi": 96,
            "tiled": False, "full_resolution": True, "1_page_per_image_view": True,
            "pages_inspected": 1, "parts": len(rows), "total_shard_pages": len(rows), "claim_comment_id": 104,
        })
        if replacement:
            aliases = {"original_shard_id": "fixture-original-shard", "untiled_assignment_comment_id": "106"}
            assignment.update(aliases)
            header.update(aliases, inspection_mode="direct_page_image", anchor_poppler_version=VERSION)
        else:
            header["confirmation_comment_id"] = 105
        rows[-1].update(review_status="needs_fix", findings=[{
            "finding_id": "fixture-cloud-finding", "severity": "P2", "status": "open",
            "description": "Fixture description with literal JSON: { page }.",
            "verification_evidence": "Fixture: I inspected the last line of the physical page.",
        }])
        return assignment, [
            {**header, "part": part, "open_findings_count": len(row["findings"]),
             "pages": [{**row, "anchor_sha256_match": True}]}
            for part, row in enumerate(rows, 1)
        ]

    def test_normalize_cloud_shards_preserves_both_receipt_shapes_at_exact_bytes(self) -> None:
        manifest, state, shards = self.initial_plan()
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                label = f"variant-{replacement}"
                approval, receipts = self.cloud_receipts(manifest, shards, replacement=replacement)
                if replacement:
                    receipts[-1]["pages"][0]["findings"][0]["severity"] = "Polish"
                    receipts[-1]["poppler_version"] = "26.07.0"
                    receipts[-1]["anchor_poppler_version"] = "22.12.0"
                parts = []
                for index, document in enumerate(receipts):
                    # Extracted JSON can omit a final LF; hash those exact bytes.
                    raw = json.dumps(document, indent=1).encode("ascii")
                    path = self.root / f"{label}-{index}.json"
                    path.write_bytes(raw)
                    parts.append(Snapshot(path, raw))
                output = self.root / f"{label}-batch.json"
                result = self.run_cli(
                    "normalize-cloud-shards", self.inventory, manifest=manifest, state=state, shards=shards,
                    cloud_assignment=self.seal_json(f"{label}-approval", approval), cloud_parts=parts, output=output,
                )
                self.assert_ok(result)
                batch = self.read_snapshot(output)
                payload = batch.json()
                self.assertEqual(json.loads(result.stdout)["batch_sha256"], batch.digest)
                self.assertEqual(payload["cloud_source"]["assignment"], approval)
                for extracted, source, row, part in zip(receipts, payload["cloud_source"]["parts"], payload["pages"], parts):
                    self.assertEqual(source, {"sha256": part.digest, "header": {
                        key: value for key, value in extracted.items() if key != "pages"
                    }})
                    retained = dict(row)
                    evidence = dict(retained.pop("cloud_evidence"))
                    aliases = evidence.pop("severity_aliases", [])
                    self.assertEqual(evidence, {
                        "anchor_sha256_match": True, "part_sha256": part.digest,
                        "observer_poppler_version": extracted["poppler_version"], "producer_poppler_version": None,
                    })
                    if replacement and row["findings"]:
                        self.assertEqual(len(row["findings"]), 1)
                        finding, = row["findings"]
                        self.assertEqual(finding["severity"], "P3")
                        self.assertEqual(aliases, [{"finding_id": finding["finding_id"], "original_severity": "Polish"}])
                        retained["findings"] = [{**finding, "severity": aliases[0]["original_severity"]}]
                    else:
                        self.assertEqual(aliases, [])
                    self.assertEqual({**retained, "anchor_sha256_match": True}, extracted["pages"][0])
                after = self.ingest(
                    self.inventory, manifest, state, shards, batch, self.root / f"{label}-next.json",
                )
                self.assertEqual(after.json()["editions"]["band1"]["pages"][:2], payload["pages"])
                self.assertEqual(self.report(self.inventory, manifest, after)["open_findings"], 1)
                self.assert_release(self.inventory, manifest, after, "fail")

    def test_cloud_carry_and_ledger_retain_source_provenance_across_attestation_changes(self) -> None:
        imported = self.manifest(self.inventory, "unverified")
        receipt = self.producer_receipt(imported, "trusted", "22.12.0")
        pinned = self.manifest(self.inventory, "trusted", producer_receipt=receipt)
        alternate = self.producer_receipt(imported, "alternate", "23.01.0")
        changed_producer = self.manifest(self.inventory, "changed-producer", producer_receipt=alternate)
        for label, original, revised, producer in (
            ("to-pinned", imported, pinned, None), ("from-pinned", pinned, imported, "22.12.0"),
        ):
            with self.subTest(transition=label):
                state, shards = self.plan(self.inventory, original, label)
                approval, receipts = self.cloud_receipts(original, shards, replacement=True)
                if producer is not None:
                    # A conflicting producer claim is checked only against a pinned producer receipt.
                    wrong = self.root / f"{label}-wrong.json"
                    assignment = self.seal_json(f"{label}-assignment", approval)
                    result = self.run_cli(
                        "normalize-cloud-shards", self.inventory, manifest=original, state=state, shards=shards,
                        cloud_assignment=assignment, output=wrong,
                        cloud_parts=[self.seal_json(f"{label}-wrong-{n}", p) for n, p in enumerate(receipts)],
                    )
                    self.assert_invalid(result, wrong)
                    self.assertIn("anchor producer version mismatch", result.stderr)
                    for part in receipts:
                        part["anchor_poppler_version"] = producer
                output = self.root / f"{label}-batch.json"
                self.assert_ok(self.run_cli(
                    "normalize-cloud-shards", self.inventory, manifest=original, state=state, shards=shards,
                    cloud_assignment=self.seal_json(f"{label}-assignment", approval), output=output,
                    cloud_parts=[self.seal_json(f"{label}-part-{n}", p) for n, p in enumerate(receipts)],
                ))
                after = self.ingest(self.inventory, original, state, shards, self.read_snapshot(output),
                                    self.root / f"{label}-reviewed.json")
                clean, finding_page = after.json()["editions"]["band1"]["pages"][:2]
                self.assertEqual(clean["cloud_evidence"]["producer_poppler_version"], producer)
                self.assertEqual(clean["cloud_evidence"]["observer_poppler_version"], "25.09.0")
                next_state, _ = self.plan(self.inventory, revised, f"{label}-replan",
                                          old_manifest=original, old_state=after)
                snapshot = next_state.json()
                self.assertEqual(snapshot["editions"]["band1"]["pages"][0], clean)
                origin = snapshot["prior_findings"][0]["origin_evidence"]
                self.assertEqual(origin["cloud_evidence"], finding_page["cloud_evidence"])
                self.assertEqual(origin["manifest_sha256"], original.digest)
                self.assertEqual(self.report(self.inventory, revised, next_state)["open_findings"], 1)
                if producer is not None:
                    reinspection, _ = self.plan(self.inventory, changed_producer, "reinspection",
                                                old_manifest=original, old_state=after)
                    self.assertIn({"edition": "band1", "page_number": 1, "reason": "renderer_changed"},
                                  reinspection.json()["invalidated"])

    def test_normalize_cloud_shards_rejects_wrong_receipts_and_snapshot_links(self) -> None:
        manifest, state, shards = self.initial_plan()
        assignment, receipts = self.cloud_receipts(manifest, shards, replacement=True)
        approval = self.seal_json("approved-cloud-assignment", assignment)

        def normalize(label, parts, **overrides):
            output = self.root / f"{label}-normalized.json"
            options = dict(manifest=manifest, state=state, shards=shards, cloud_assignment=approval)
            options.update(overrides)
            return self.run_cli(
                "normalize-cloud-shards", self.inventory, **options, cloud_parts=parts, output=output,
            ), output

        def seal(label, docs):
            return [self.seal_json(f"{label}-part-{i}", doc) for i, doc in enumerate(docs)]

        good = seal("good-cloud", receipts)
        result, output = normalize("good-cloud", good)
        self.assert_ok(result)
        batch = self.read_snapshot(output)
        wrong_mapping = self.seal_json("wrong-pipeline-mapping", {
            **assignment, "pipeline_shard_id": shards.json()["shards"][1]["shard_id"],
        })
        for label, parts, overrides in (
            ("wrong-pipeline-mapping", good, {"cloud_assignment": wrong_mapping}),
            ("missing", good[:1], {}), ("unordered", good[::-1], {}), ("duplicate-part", [good[0]] * 2, {}),
            ("manifest-pin", good, {"manifest_sha256": "0" * 64}),
            ("state-pin", good, {"state_sha256": "0" * 64}),
            ("shards-pin", good, {"shards_sha256": "0" * 64}),
        ):
            with self.subTest(label=label):
                self.assert_invalid(*normalize(label, parts, **overrides))
        for label, key, value in (
            ("wrong-shard", "shard_id", "fixture-other-shard"), ("wrong-owner", "owner", "fixture-other-owner"),
            ("wrong-task", "task_id", "fixture-other-task"), ("wrong-commit", "commit_sha", "b" * 40),
            ("wrong-run", "run_id", 203), ("wrong-artifact", "artifact_id", 204),
            ("wrong-assignment", "assignment_comment_id", 207), ("wrong-untiled", "untiled_assignment_comment_id", "208"),
            ("inconsistent-claim", "claim_comment_id", 209), ("wrong-pdf", "pdf_sha256", "0" * 64),
            ("wrong-shard-size", "total_shard_pages", 3), ("wrong-part-size", "pages_inspected", 2),
            ("wrong-finding-count", "open_findings_count", 0), ("tiled", "tiled", True),
            ("not-full-size", "full_resolution", False), ("not-one-per-view", "1_page_per_image_view", 1),
            ("wrong-dpi", "dpi", 96.0), ("invalid-anchor-version", "anchor_poppler_version", "unknown"),
            ("unexpected-field", "adjudications", []),
        ):
            with self.subTest(label=label):
                changed = deepcopy(receipts)
                changed[-1][key] = value
                self.assert_invalid(*normalize(label, seal(label, changed)))
        for label, key, value in (
            ("wrong-reviewer", "reviewer_id", "someone-else"), ("wrong-model", "reviewer_model", "some-other-model"),
            ("range", "page_number", 3), ("overlap", "page_number", 1),
            ("wrong-png", "rendered_page_sha256", "0" * 64), ("anchor-mismatch", "anchor_sha256_match", False),
            ("no-direct-review", "inspection_mode", "contact_sheet"), ("unknown-page-field", "extra", "lost?"),
        ):
            with self.subTest(label=label):
                changed = deepcopy(receipts)
                changed[-1]["pages"][0][key] = value
                if key == "page_number":
                    expected = manifest.json()["editions"]["band1"]["pages"][value - 1]
                    changed[-1]["pages"][0]["rendered_page_sha256"] = expected["rendered_page_sha256"]
                self.assert_invalid(*normalize(label, seal(label, changed)))

        for label, extra in (("lowercase-polish", {"severity": "polish"}),
                             ("spaced-polish", {"severity": "Polish "}),
                             ("extra-finding-field", {"severity": "Polish", "adjudication": "fixture"})):
            with self.subTest(label=label):
                changed = deepcopy(receipts)
                changed[-1]["pages"][0]["findings"][0].update(extra)
                self.assert_invalid(*normalize(label, seal(label, changed)))

        changed = deepcopy(receipts)
        page = changed[-1]["pages"][0]
        page["review_status"] = "verified"
        page["findings"][0]["status"] = "verified"
        changed[-1]["open_findings_count"] = 0
        self.assert_invalid(*normalize("self-closure", seal("self-closure", changed)))

        unrelated = self.seal_json("unrelated", self.batch_document(manifest, shards.json()["shards"][1]))
        newer = self.ingest(self.inventory, manifest, state, shards, unrelated, self.root / "newer-state.json")
        stale_output = self.root / "stale-next.json"
        self.assert_invalid(self.run_cli(
            "ingest-batch", self.inventory, state=newer, shards=shards, manifest=manifest, batch=batch,
            batch_approval=self.batch_approval(manifest, newer, shards, batch), state_out=stale_output,
        ), stale_output)
        good[1].path.write_bytes(good[1].data + b" ")
        self.assert_invalid(*normalize("corrupted-bytes", good))
        nearby_png = self.inventory.render_root / "band1" / "page-2.png"
        nearby_png.write_bytes(pixel_png(6))
        self.assert_invalid(*normalize("mismatched-live-inventory", seal("pristine", receipts)))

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
                    "ingest-batch", manifest=manifest, state=state, shards=shards, batch=batch,
                    batch_approval=self.batch_approval(manifest, state, shards, batch), state_out=next_state,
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
