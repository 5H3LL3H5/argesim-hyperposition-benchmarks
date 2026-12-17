"""Offline mutation tests; all modified ZIPs have a recomputed manifest hash."""
from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import stat
import subprocess
import types
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest import mock

from scripts import m14_offline_acceptance as m14
from scripts import release_archive_guard as guard
from tests.release_fixture import (
    ALL_NAMES, BUILD_INFO, CORE_NAMES, EXPERIMENTS, F, FIELD_INDEX, FIELD_ROOT,
    MINI_ROOT, PRODUCER, Fixture, digest, encoded,
)

BASE = Path(__file__).resolve().parents[1]


def load_producer(path, fixture):
    """Use actual producer ASTs; exclude only unrelated scientific/PDF imports."""
    syntax = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    nodes = [n for n in syntax.body
             if isinstance(n, (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign,
                               ast.FunctionDef, ast.ClassDef))
             and not (isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0]
                      in ('book', 'labs', 'scripts'))]
    scope = {'__file__': str(fixture.root / PRODUCER), '__name__': 'isolated_producer',
             'compact': types.SimpleNamespace(
                 MATERIAL=fixture.root / 'docs/lehrbuch/studienbuch/material',
                 MATERIAL_TYPES={'.csv', '.json', '.npy', '.npz', '.pdf', '.py', '.txt'}),
             'release_archive_guard': guard,
             'build_books': types.SimpleNamespace(build_books=mock.Mock(
                 side_effect=AssertionError('PDF build attempted')))}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), scope)
    scope.update(REVISION='v12', verify_measurements=mock.Mock(), verify_legacy_lab=mock.Mock())
    return scope


class ReleaseArchiveTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.addCleanup(self.f.close)

    def publish(self, entries, **kwargs):
        self.f.publish(entries, **kwargs)
        self.assertEqual(json.loads(self.f.manifest.read_bytes())['outputs_sha256'][self.f.archive.name],
                         digest(self.f.archive.read_bytes()))

    def verify(self, **kwargs):
        options = dict(expected_commit=self.f.head, edition='v12', manifest=self.f.manifest)
        options.update(kwargs)
        return guard.verify_archive(self.f.root, self.f.archive, **options)

    def reject(self, entries, message, **kwargs):
        self.publish(entries)
        with self.assertRaisesRegex(guard.Reject, message):
            self.verify(**kwargs)

    def test_positive_variants(self):
        for variant, complete, count, parts in [('core', False, 7, 8), ('core', True, 20, 10), ('full', False, 20, 10)]:
            with self.subTest(variant=variant, core_all=complete):
                self.publish(self.f.members(variant, complete))
                result = self.verify(variant=variant, core_all=complete)
                self.assertEqual((result['labs'], result['minis'], result['field_parts']), (count, 18, parts))

    def test_each_of_original_82_losses(self):
        paths = [BUILD_INFO, FIELD_INDEX] + [FIELD_ROOT + p for p in self.f.fields[F]['parts']]
        paths += [MINI_ROOT + mini + '/' + p for mini in EXPERIMENTS
                  for p in ('run.py', 'README.md', 'contract.json', 'SHA256SUMS')]
        self.assertEqual(len(paths), 82)
        for path in paths:
            with self.subTest(missing=path):
                entries = self.f.members()
                del entries[path]
                self.reject(entries, 'missing 1 required')

    def test_combined_82_member_regression(self):
        entries = {p: d for p, d in self.f.members().items()
                   if p not in (BUILD_INFO, FIELD_INDEX) and not p.startswith((MINI_ROOT, FIELD_ROOT))}
        self.reject(entries, 'missing 82 required')

    def test_each_of_7_core_and_20_full_labs(self):
        for variant, labs in [('core', CORE_NAMES), ('full', ALL_NAMES)]:
            for lab in labs:
                with self.subTest(variant=variant, missing_lab=lab):
                    entries = {p: d for p, d in self.f.members(variant).items()
                               if not p.startswith(f'labs/{lab}/')}
                    self.reject(entries, 'missing', variant=variant)

    def test_each_standard_lab_component(self):
        parts = ('README.md', 'model.py', 'impl.py', 'config/lab_config.json', 'evaluate.py',
                 'exercises.md', 'tests/test_lab.py', 'experiments/run_experiment.py',
                 'reference/reference_summary.json', 'results/SHA256SUMS', 'figures/generate_figures.py')
        for part in parts:
            with self.subTest(part=part):
                entries = self.f.members()
                del entries['labs/cp2_feldlabor/' + part]
                self.reject(entries, 'missing')

    def test_same_count_impostors(self):
        for old, new in [(MINI_ROOT + EXPERIMENTS[-1] + '/', MINI_ROOT + 'me99_impostor/'),
                         ('labs/cp2_feldlabor/', 'labs/impostor/')]:
            with self.subTest(old=old):
                entries = {(p.replace(old, new) if p.startswith(old) else p): d
                           for p, d in self.f.members().items()}
                self.reject(entries, 'missing')

    def test_source_has_approved_names_not_just_counts(self):
        for source in ('labs/codano', MINI_ROOT + EXPERIMENTS[-1]):
            with self.subTest(source=source):
                old = self.f.root / source
                other = old.with_name('impostor')
                old.rename(other)
                self.f.commit()
                self.reject(self.f.members(), 'approved')
                other.rename(old)
                self.f.commit()

    def test_changed_programs_runtimes_and_compatibility_aliases(self):
        paths = (MINI_ROOT + EXPERIMENTS[0] + '/run.py', 'labs/revisionspruefung/impl.py',
                 'argesim_benchmarks/__init__.py', 'labs/_shared/field_loader.py', 'pruefen.py',
                 'rechenlabor/auditproben.py', 'beispiele/benchmarkbilanz.py',
                 'START_HIER.txt', 'book/figures/band1/fixture.svg')
        for path in paths:
            with self.subTest(path=path):
                entries = self.f.members()
                entries[path] += b'changed\n'
                self.reject(entries, 'Git blob mismatch')

    def test_missing_compatibility_paths(self):
        for path in ('pruefen.py', 'rechenlabor/grundlagen.py', 'START_HIER.txt',
                     'rechenlabor/qss_pruefung/quellen/nsa_devs/__init__.py'):
            with self.subTest(path=path):
                entries = self.f.members()
                del entries[path]
                self.reject(entries, 'missing')

    def test_unexpected_member(self):
        entries = self.f.members()
        entries['unreviewed.py'] = b'pass\n'
        self.reject(entries, 'unexpected archive')

    def test_field_catalog_cannot_hide_missing_or_reordered_parts(self):
        for action in ('remove', 'reverse'):
            with self.subTest(action=action):
                entries = self.f.members()
                catalog = json.loads(entries[FIELD_INDEX])
                if action == 'remove':
                    del entries[FIELD_ROOT + catalog[F]['parts'].pop()]
                else:
                    catalog[F]['parts'].reverse()
                entries[FIELD_INDEX] = encoded(catalog)
                self.reject(entries, 'missing|field index differs')

    def test_rehashed_field_bytes_and_forged_inner_digest(self):
        entries = self.f.members()
        catalog = json.loads(entries[FIELD_INDEX])
        part = FIELD_ROOT + catalog[F]['parts'][0]
        entries[part] = b'X' + entries[part][1:]
        catalog[F]['sha256'] = digest(b''.join(entries[FIELD_ROOT + p] for p in catalog[F]['parts']))
        entries[FIELD_INDEX] = encoded(catalog)
        self.reject(entries, 'field index differs')

    def test_field_concatenation_size_hash_and_order(self):
        saved = json.loads(json.dumps(self.f.fields))
        for action in ('size', 'sha256', 'order'):
            with self.subTest(action=action):
                self.f.fields = json.loads(json.dumps(saved))
                if action == 'size':
                    self.f.fields[F]['size'] += 1
                elif action == 'sha256':
                    self.f.fields[F]['sha256'] = '0' * 64
                else:
                    self.f.fields[F]['parts'].reverse()
                self.f.put(FIELD_INDEX, encoded(self.f.fields))
                self.f.commit()
                self.reject(self.f.members(), 'field concatenation')

    def test_full_expansions_missing_corrupt_and_surplus(self):
        member = next(iter(self.f.expanded))
        for action in ('remove', 'change', 'surplus'):
            with self.subTest(action=action):
                entries = self.f.members('full')
                if action == 'remove':
                    del entries[member]
                elif action == 'change':
                    entries[member] = b'corrupt'
                else:
                    entries['rechenlabor/field_x/extra.csv'] = b'0,1\n'
                self.reject(entries, 'expanded field|unexpected archive', variant='full')

    def test_nested_field_safety_with_matching_git_and_catalog(self):
        for bad in ('../escape', '/absolute', 'other/data.csv'):
            with self.subTest(member=bad):
                payload = io.BytesIO()
                with zipfile.ZipFile(payload, 'w') as archive:
                    archive.writestr(bad, b'data')
                self.f.set_field(F, payload.getvalue(), 8)
                self.f.commit()
                self.reject(self.f.members(), 'unsafe|invalid field member')

    def test_nested_symlink_duplicate_and_crc(self):
        for mode in ('symlink', 'duplicate', 'crc'):
            with self.subTest(mode=mode):
                payload = io.BytesIO()
                member = 'rechenlabor/field_f/data.csv'
                with zipfile.ZipFile(payload, 'w') as archive:
                    info = zipfile.ZipInfo(member)
                    if mode == 'symlink':
                        info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    archive.writestr(info, b'UNIQUE_PAYLOAD')
                    if mode == 'duplicate':
                        with warnings.catch_warnings():
                            warnings.simplefilter('ignore', UserWarning)
                            archive.writestr(member, b'other')
                data = payload.getvalue()
                if mode == 'crc':
                    data = data.replace(b'UNIQUE_PAYLOAD', b'WRONG__PAYLOAD', 1)
                self.f.set_field(F, data, 8)
                self.f.commit()
                self.publish(self.f.members())
                with self.assertRaises((guard.Reject, zipfile.BadZipFile)):
                    self.verify()

    def test_stale_mini_checksums_with_matching_git(self):
        self.f.put(MINI_ROOT + EXPERIMENTS[0] + '/run.py', b'print("changed")\n')
        self.f.commit()
        self.reject(self.f.members(), 'mini checksum mismatch')

    def test_mini_checksum_inventory_and_identity(self):
        prefix = MINI_ROOT + EXPERIMENTS[0] + '/'
        self.f.put(prefix + 'SHA256SUMS', (digest(self.f.files[prefix + 'run.py']) + '  run.py\n').encode())
        self.f.commit()
        self.reject(self.f.members(), 'incomplete mini checksums')
        self.f.put(prefix + 'contract.json', encoded({'mini_experiment_id': 'me99_wrong'}))
        self.f.commit()
        self.reject(self.f.members(), 'mini identity mismatch')

    def test_invalid_nonexistent_and_noncommit_git_ids(self):
        for ref in ('main', 'a' * 7, '0' * 40, self.f.git('rev-parse', 'HEAD:' + PRODUCER)):
            with self.subTest(ref=ref):
                entries = self.f.members()
                meta = json.loads(entries[BUILD_INFO])
                meta['commit'] = ref
                entries[BUILD_INFO] = encoded(meta)
                self.reject(entries, 'commit|Git', allow_ancestor=True)

    def test_expected_commit_is_external(self):
        self.publish(self.f.members())
        with self.assertRaisesRegex(guard.Reject, 'Git'):
            self.verify(expected_commit='0' * 40)

    def test_ancestor_requires_identical_complete_package_inputs(self):
        self.publish(self.f.members())
        self.f.put('publication-note.txt', b'unrelated metadata\n')
        self.f.commit()
        with self.assertRaisesRegex(guard.Reject, 'differs from expected'):
            self.verify()
        self.verify(allow_ancestor=True)
        self.f.put('docs/lehrbuch/studienbuch/material/START_HIER.txt', b'changed alias\n')
        self.f.commit()
        with self.assertRaisesRegex(guard.Reject, 'different package inputs'):
            self.verify(allow_ancestor=True)

    def test_changed_producer_rejects_ancestor(self):
        self.publish(self.f.members())
        self.f.put(PRODUCER, b'REVISION = "v12"\n# changed producer\n')
        self.f.commit()
        with self.assertRaisesRegex(guard.Reject, 'producer source changed'):
            self.verify(allow_ancestor=True)

    def test_real_nonancestor_commit(self):
        initial = self.f.head
        self.f.git('checkout', '-qb', 'fork')
        self.f.put('fork.txt', b'fork\n')
        self.f.commit()
        self.reject(self.f.members(), 'not an ancestor', expected_commit=initial, allow_ancestor=True)

    def test_git_exit_1_distinct_from_operational_errors(self):
        for code in (1, 2, 128):
            with self.subTest(returncode=code):
                result = subprocess.CompletedProcess(['git'], code, b'', b'failure')
                with mock.patch.object(guard.subprocess, 'run', return_value=result):
                    if code == 1:
                        self.assertIsNone(guard.git(self.f.root, 'merge-base', allow_negative=True))
                    else:
                        with self.assertRaisesRegex(guard.Reject, 'Git.*failed'):
                            guard.git(self.f.root, 'merge-base', allow_negative=True)

    def test_dirty_worktree_and_environment_are_not_oracles(self):
        self.publish(self.f.members())
        self.f.put('labs/revisionspruefung/impl.py', b'dirty\n')
        with mock.patch.dict(os.environ, {'GIT_DIR': '/nonexistent', 'GIT_WORK_TREE': '/nonexistent',
                                          'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'core.bare',
                                          'GIT_CONFIG_VALUE_0': 'true'}):
            self.verify()

    def test_git_replace_is_ignored(self):
        self.publish(self.f.members())
        initial = self.f.head
        self.f.put('labs/revisionspruefung/impl.py', b'changed revision\n')
        newer = self.f.commit()
        self.f.git('replace', initial, newer)
        self.verify(expected_commit=initial)

    def test_missing_git_and_wrong_root(self):
        self.publish(self.f.members())
        for root in (self.f.base, self.f.root / 'labs'):
            with self.subTest(root=str(root)):
                with self.assertRaisesRegex(guard.Reject, 'Git|root mismatch'):
                    guard.verify_archive(root, self.f.archive, expected_commit=self.f.head, edition='v12')

    def test_git_symlink_package_input(self):
        path = self.f.root / 'labs/revisionspruefung/impl.py'
        path.unlink()
        path.symlink_to('../../outside.py')
        self.f.commit()
        self.reject(self.f.members(), 'nonregular Git')

    def test_version_binding_all_layers(self):
        entries = self.f.members()
        self.publish(entries, edition='v11.1')
        with self.assertRaisesRegex(guard.Reject, 'manifest edition'):
            self.verify()
        meta = json.loads(entries[BUILD_INFO])
        meta['edition'] = 'v11.1'
        entries[BUILD_INFO] = encoded(meta)
        self.reject(entries, 'M14 edition')
        self.f.put(PRODUCER, b'REVISION = "v11.1"\n')
        self.f.commit()
        self.publish(entries, edition='v11.1')
        with self.assertRaisesRegex(guard.Reject, 'source edition'):
            self.verify()

    def test_legacy_schema1_and_required_edition(self):
        entries = self.f.members()
        meta = json.loads(entries[BUILD_INFO])
        del meta['edition']
        entries[BUILD_INFO] = encoded(meta)
        self.publish(entries)
        self.assertEqual(self.verify()['edition_metadata'], 'derived-from-git-schema-1')
        with self.assertRaisesRegex(guard.Reject, 'edition is required'):
            self.verify(require_edition_metadata=True)

    def test_wrong_variant_schema_and_boolean(self):
        for changes in ({'variant': 'full'}, {'core_all': True}, {'schema_version': 2},
                        {'schema_version': True}, {'core_all': 0}, {'extra': 'unapproved'}):
            with self.subTest(changes=changes):
                entries = self.f.members()
                meta = json.loads(entries[BUILD_INFO])
                meta.update(changes)
                entries[BUILD_INFO] = encoded(meta)
                self.reject(entries, 'M14 metadata')

    def test_duplicate_json_and_zip_members(self):
        entries = self.f.members()
        entries[BUILD_INFO] = b'{"commit":"a","commit":"b"}'
        self.reject(entries, 'duplicate JSON key')
        self.publish(self.f.members(), duplicate=BUILD_INFO)
        with self.assertRaisesRegex(guard.Reject, 'duplicate member'):
            self.verify()

    def test_unsafe_outer_paths_and_symlink(self):
        for path in ('../escape', '/absolute', 'a/../b', 'a//b', './b', 'C:/x', 'a\\b'):
            with self.subTest(path=path):
                entries = self.f.members()
                entries[path] = b'x'
                self.reject(entries, 'unsafe archive')
        info = zipfile.ZipInfo('pruefen.py')
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.publish(self.f.members(), info_override=info)
        with self.assertRaisesRegex(guard.Reject, 'nonregular member'):
            self.verify()

    def test_cli_returns_nonzero_with_consistent_manifest(self):
        entries = self.f.members()
        del entries[BUILD_INFO]
        self.publish(entries)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = guard.main(['--repo', str(self.f.root), '--archive', str(self.f.archive),
                               '--manifest', str(self.f.manifest), '--edition', 'v12',
                               '--expected-commit', self.f.head])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output.getvalue())['status'], 'FAIL')

    def test_actual_producer_builds_all_variants_without_pdf(self):
        csv_path = 'argesim_benchmarks/data/c18_synthetic_traces.csv'
        notice = 'docs/C18_FIGURE_RECONSTRUCTION.md'
        for path in (csv_path, notice):
            self.f.put(path, (BASE / path).read_bytes())
        self.f.commit()
        scope = load_producer(BASE / PRODUCER, self.f)
        for variant, complete in (('core', False), ('core', True), ('full', False)):
            with self.subTest(variant=variant, core_all=complete):
                target = self.f.base / (variant + str(complete) + '.zip')
                scope['_offline_lab'](target, variant=variant, core_all=complete)
                result = guard.verify_archive(self.f.root, target, expected_commit=self.f.head,
                                              edition='v12', variant=variant, core_all=complete,
                                              require_edition_metadata=True)
                self.assertEqual(result['minis'], 18)
                with zipfile.ZipFile(target) as package:
                    self.assertEqual(package.read(csv_path), self.f.files[csv_path])
                    self.assertEqual(package.read(notice), self.f.files[notice])
                    copies = [name for name in package.namelist()
                              if Path(name).name == Path(notice).name]
                    self.assertEqual(copies, [notice])
        # Laborquellen includes solver copies outside the root package tree.
        entries = {}
        scope['_collect_solver_copies'](entries, include_package=False)
        for path in (csv_path, notice):
            self.assertEqual(entries[path][0], self.f.root / path)
        scope['build_books'].build_books.assert_not_called()

    def test_actual_producer_archives_pass_m14_metadata_and_git_provenance(self):
        for path in (m14.C18_TRACES, m14.C18_NOTICE,
                     "labs/qss_pruefung/results/messung/extension.csv"):
            self.f.put(path, (BASE / path).read_bytes())
        self.f.commit()
        scope = load_producer(BASE / PRODUCER, self.f)
        core, full = (self.f.base / name for name in ("core.zip", "full.zip"))
        scope["_offline_lab"](core, variant="core")
        scope["_offline_lab"](full, variant="full")
        # This small producer fixture covers metadata and canonical bytes,
        # not actual offline lab execution.
        with mock.patch.object(m14, "_accept_execution"):
            report = m14.accept(self.f.root, self.f.head, core, full, 5)
        for gate in ("A01", "A04"):
            self.assertEqual(report["gates"][gate]["status"], "PASS", report["gates"][gate])
        scope["build_books"].build_books.assert_not_called()

    def test_producer_ignores_git_environment_overrides(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        target = self.f.base / 'environment.zip'
        with mock.patch.dict(os.environ, {'GIT_DIR': '/nonexistent', 'GIT_WORK_TREE': '/nonexistent'}):
            scope['core_lab'](target)
        result = guard.verify_archive(self.f.root, target, expected_commit=self.f.head,
                                      edition='v12', require_edition_metadata=True)
        self.assertEqual(result['labs'], 7)

    def test_producer_rejection_keeps_existing_output(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        original = scope['_collect_lab_tree']
        def incomplete(entries, *args, **kwargs):
            original(entries, *args, **kwargs)
            del entries[MINI_ROOT + EXPERIMENTS[0] + '/run.py']
        scope['_collect_lab_tree'] = incomplete
        target = self.f.base / 'existing.zip'
        target.write_bytes(b'PRESERVE EXISTING ARTIFACT')
        with self.assertRaisesRegex(guard.Reject, 'missing'):
            scope['core_lab'](target)
        self.assertEqual(target.read_bytes(), b'PRESERVE EXISTING ARTIFACT')

    def test_no_git_fails_before_publication_or_pdf(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        with mock.patch.object(guard, 'repository_head', side_effect=guard.Reject('Git unavailable')):
            for name in ('core_lab', 'package_existing', 'build'):
                with self.subTest(entrypoint=name):
                    with self.assertRaisesRegex(guard.Reject, 'Git unavailable'):
                        scope[name](self.f.base / 'uncreated')
        self.assertFalse((self.f.base / 'uncreated').exists())
        scope['verify_measurements'].assert_not_called()
        scope['build_books'].build_books.assert_not_called()

    def test_patched_check_rejects_rehashed_incomplete_publication(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        entries = self.f.members()
        del entries[BUILD_INFO]
        self.f.archive = self.f.base / scope['LAB']
        self.f.manifest = self.f.base / scope['RECORD']
        self.publish(entries)
        for name in (*scope['ALL_PDFS'], scope['OPERATOR_LAB']):
            (self.f.base / name).write_bytes(b'fixture only, never parsed as PDF')
        self.f.manifest.write_bytes(encoded(scope['distribution_record'](self.f.base)))
        with self.assertRaisesRegex(guard.Reject, 'missing'):
            scope['check'](self.f.base, expected_edition='v12')

    def test_external_edition_rejects_self_consistent_old_source(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        scope['REVISION'] = 'v11.1'
        self.f.put(PRODUCER, b'REVISION = "v11.1"\n')
        self.f.commit()
        with self.assertRaisesRegex(ValueError, 'Requested edition'):
            scope['check'](self.f.base, expected_edition='v12')
        scope['verify_measurements'].assert_not_called()

    def test_manifest_edition_preflight_has_no_artifact_or_toolchain_dependency(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        cmd = ["--check-manifest-edition", "--expected-edition", "v12.0", "--output-dir", str(self.f.base)]
        manifest = self.f.base / scope["RECORD"]
        for edition, proceed in (("v11.1", False), ("v12.0", True)):
            manifest.write_bytes(encoded({"edition": edition}))
            with self.subTest(edition=edition):
                if proceed:
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(scope["main"](cmd), 0)
                else:
                    with self.assertRaisesRegex(SystemExit, "manifest edition"):
                        scope["main"](cmd)
        scope["verify_measurements"].assert_not_called()
        scope["build_books"].build_books.assert_not_called()

    def test_package_only_cannot_rehash_or_write(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        directory = self.f.base / "old-edition"
        directory.mkdir()
        pdf = directory / scope["PDF"]
        pdf.write_bytes(b"previous bytes")
        with self.assertRaisesRegex(SystemExit, "same-source render receipt"):
            scope["main"](["--package-only", "--output-dir", str(directory)])
        self.assertEqual(list(directory.iterdir()), [pdf])
        self.assertEqual(pdf.read_bytes(), b"previous bytes")
        scope["verify_measurements"].assert_not_called()

    def test_dirty_source_blocks_build_before_output(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        self.f.put("unreviewed", b"new input")
        target = self.f.base / "fresh"
        with self.assertRaisesRegex(ValueError, "clean source"):
            scope["build"](target)
        self.assertFalse(target.exists())
        scope["build_books"].build_books.assert_not_called()

    def test_all_volume_build_records_the_finished_attached_bytes(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        out = self.f.base / "fresh"
        def compile_once(*, output_dir, **kwargs):
            self.assertFalse(any(output_dir.iterdir()))
            for name in scope["ALL_PDFS"]:
                (output_dir / name).write_bytes(b"raw")
            return 0, {}
        compiler = scope["build_books"].build_books
        compiler.side_effect = compile_once
        scope.update(expected_attachments=lambda: {}, verify_published_pdf=mock.Mock(),
                     publish_pdf=lambda raw, dest, attachments: dest.write_bytes(raw.read_bytes() + b" attached"),
                     core_lab=lambda target: target.write_bytes(b"core"),
                     operator_lab=lambda target: target.write_bytes(b"operator"), check=mock.Mock())
        receipt = scope["build"](out)
        self.assertEqual(receipt["source_commit"], self.f.head)
        compiler.assert_called_once()
        hashes = json.loads((out / scope["RECORD"]).read_bytes())["outputs_sha256"]
        self.assertEqual(hashes[scope["PDF"]], digest(b"raw attached"))
        self.assertEqual(receipt["pdf_sha256"], {name: hashes[name] for name in scope["ALL_PDFS"]})
        self.assertEqual(receipt["outputs_sha256"], hashes)
        self.assertEqual(receipt["manifest_sha256"], digest((out / scope["RECORD"]).read_bytes()))
        self.assertEqual(hashes, {name: digest((out / name).read_bytes()) for name in hashes})

    def test_candidate_check_requires_an_independent_edition_without_artifacts(self):
        scope = load_producer(BASE / PRODUCER, self.f)
        candidate = ['--check-source-edition', '--output-dir', str(self.f.base)]
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as missing:
            scope['main'](candidate)
        self.assertEqual(missing.exception.code, 2)
        with self.assertRaisesRegex(SystemExit, 'differs from producer'):
            scope['main'](candidate + ['--expected-edition', 'v11.1'])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(scope['main'](candidate + ['--expected-edition', 'v12']), 0)
        scope['verify_measurements'].assert_not_called()
        scope['build_books'].build_books.assert_not_called()


if __name__ == '__main__':
    unittest.main()
