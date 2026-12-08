"""Mutation tests using tiny, real Git trees and checksum-consistent ZIPs."""
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

from scripts import release_archive_guard as guard


class ReleaseArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'repo'
        self.root.mkdir()
        self.archive = Path(self.tmp.name) / 'lab.zip'
        self.manifest = self.archive.with_suffix('.json')
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        self.files = {}
        self.labs = sorted(guard.CORE | {f'lab{i:02}' for i in range(13)})
        self.put(guard.BUILDER, b'REVISION = "v12"\n')
        for lab in self.labs:
            self.put(f'labs/{lab}/config/lab_config.json', self.encode({'field_archives': ['f.zip'] if lab in guard.CORE else ['g.zip']}))
            self.put(f'labs/{lab}/impl.py', b'pass\n')
        for i in range(18):
            for name in ('run.py', 'README.md', 'SHA256SUMS'):
                self.put(f'{guard.MINIS}ME{i+1:02}/{name}', b'fixture\n')
        self.put('labs/_shared/loader.py', b'pass\n')
        self.put('labs/core_bachelor/experiments/pruefen.py', b'pass\n')
        self.put('argesim_benchmarks/__init__.py', b'pass\n')
        self.put('nsa_devs/__init__.py', b'pass\n')
        self.fields, self.expanded = {}, {}
        for label in ('f', 'g'):
            name = f'{label}.zip'
            member = f'rechenlabor/{label}/field.csv'
            self.expanded[member] = b'0,1\n'
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as z:
                z.writestr(member, self.expanded[member])
            data = buf.getvalue()
            parts = [name + '.001', name + '.002']
            for part, piece in zip(parts, (data[:20], data[20:])):
                self.put(guard.PARTS + part, piece)
            self.fields[name] = {'parts': parts, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        self.put(guard.INDEX, self.encode(self.fields))
        self.git('add', '.')
        self.git('commit', '-qm', 'source')
        self.head = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], text=True).strip()

    @staticmethod
    def encode(data):
        return json.dumps(data).encode()

    def put(self, path, data):
        self.files[path] = data
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def members(self, variant='core', core_all=False):
        selected = self.labs if variant == 'full' or core_all else guard.CORE
        prefixes = tuple(f'labs/{lab}/' for lab in selected) + (guard.MINIS, 'labs/_shared/', 'argesim_benchmarks/', 'nsa_devs/')
        entries = {p: d for p, d in self.files.items() if p.startswith(prefixes)}
        fields = self.fields if variant == 'full' or core_all else {'f.zip': self.fields['f.zip']}
        entries[guard.INDEX] = self.encode(fields)
        for rec in fields.values():
            for part in rec['parts']:
                entries[guard.PARTS + part] = self.files[guard.PARTS + part]
        if variant == 'full':
            entries.update(self.expanded)
        entries[guard.META] = self.encode({'schema_version': 1, 'commit': self.head, 'variant': variant, 'core_all': core_all})
        entries['pruefen.py'] = self.files['labs/core_bachelor/experiments/pruefen.py']
        return entries

    def publish(self, entries, duplicate=None, manifest_edition='v12'):
        with zipfile.ZipFile(self.archive, 'w') as z:
            for path, data in entries.items():
                z.writestr(path, data)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', UserWarning)
                    z.writestr(duplicate, entries[duplicate])
        self.manifest.write_bytes(self.encode({'edition': manifest_edition, 'outputs_sha256': {self.archive.name: guard.file_hash(self.archive)}}))
        # Every mutation gets a freshly recomputed, valid outer hash.
        self.assertEqual(json.loads(self.manifest.read_bytes())['outputs_sha256'][self.archive.name], guard.file_hash(self.archive))

    def verify(self, **kw):
        args = dict(expected_commit=self.head, edition='v12', manifest=self.manifest)
        args.update(kw)
        return guard.verify_archive(self.root, self.archive, **args)

    def test_positive_variants(self):
        for variant, core_all, count in [('core', False, 7), ('core', True, 20), ('full', False, 20)]:
            with self.subTest(variant=variant, core_all=core_all):
                self.publish(self.members(variant, core_all))
                result = self.verify(variant=variant, core_all=core_all)
                self.assertEqual((result['labs'], result['minis']), (count, 18))

    def test_missing_members_with_rehashed_manifest(self):
        for path in (guard.META, guard.INDEX, guard.PARTS+'f.zip.002',
                     guard.MINIS+'ME18/run.py', guard.MINIS+'ME01/README.md',
                     'labs/revisionspruefung/impl.py', 'pruefen.py', 'nsa_devs/__init__.py'):
            with self.subTest(path=path):
                e = self.members()
                del e[path]
                self.publish(e)
                with self.assertRaisesRegex(guard.Reject, 'missing'):
                    self.verify()

    def test_full_missing_standard_lab(self):
        e = {p: d for p, d in self.members('full').items() if not p.startswith('labs/lab00/')}
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'missing'):
            self.verify(variant='full')

    def test_full_missing_or_modified_expansion(self):
        for remove in (True, False):
            e = self.members('full')
            if remove:
                del e['rechenlabor/f/field.csv']
            else:
                e['rechenlabor/f/field.csv'] = b'wrong'
            self.publish(e)
            with self.assertRaisesRegex(guard.Reject, 'expanded field'):
                self.verify(variant='full')

    def test_rehashed_changed_mini(self):
        e = self.members()
        e[guard.MINIS+'ME01/run.py'] = b'changed'
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'Git blob mismatch'):
            self.verify()

    def test_rehashed_field_index_and_part(self):
        e = self.members()
        e[guard.INDEX] = self.encode({})
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'field index'):
            self.verify()
        e = self.members()
        e[guard.PARTS+'f.zip.001'] = b'changed'
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'Git blob mismatch'):
            self.verify()

    def test_duplicate_and_unsafe_member(self):
        e = self.members()
        self.publish(e, duplicate=guard.META)
        with self.assertRaisesRegex(guard.Reject, 'duplicate'):
            self.verify()
        e['../escape'] = b'x'
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'unsafe'):
            self.verify()

    def test_nonexistent_commit(self):
        e = self.members()
        meta = json.loads(e[guard.META])
        meta['commit'] = '0'*40
        e[guard.META] = self.encode(meta)
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'Git rev-parse failed'):
            self.verify(allow_ancestor=True)

    def test_ancestor_metadata_only_allowed_if_inputs_equal(self):
        self.publish(self.members())
        self.put('note.txt', b'new unrelated file')
        self.git('add', '.')
        self.git('commit', '-qm', 'publication')
        newer = self.git('rev-parse', 'HEAD')
        with self.assertRaisesRegex(guard.Reject, 'differs from expected'):
            self.verify(expected_commit=newer)
        self.verify(expected_commit=newer, allow_ancestor=True)
        self.put('labs/revisionspruefung/impl.py', b'new content')
        self.git('add', '.')
        self.git('commit', '-qm', 'change')
        with self.assertRaisesRegex(guard.Reject, 'different canonical'):
            self.verify(expected_commit=self.git('rev-parse', 'HEAD'), allow_ancestor=True)

    def test_nonancestor_real_commit(self):
        self.git('checkout', '-qb', 'fork')
        self.put('note.txt', b'fork')
        self.git('add', '.')
        self.git('commit', '-qm', 'fork')
        other = self.git('rev-parse', 'HEAD')
        e = self.members()
        meta = json.loads(e[guard.META])
        meta['commit'] = other
        e[guard.META] = self.encode(meta)
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'not an ancestor'):
            self.verify(allow_ancestor=True)

    def test_dirty_worktree_is_not_oracle(self):
        self.publish(self.members())
        self.put('labs/revisionspruefung/impl.py', b'dirty')
        self.verify()

    def test_version_binding(self):
        self.publish(self.members(), manifest_edition='v11.1')
        with self.assertRaisesRegex(guard.Reject, 'manifest edition'):
            self.verify()
        self.publish(self.members())
        with self.assertRaisesRegex(guard.Reject, 'source edition'):
            self.verify(edition='v11.1')
        e = self.members()
        meta = json.loads(e[guard.META])
        meta['edition'] = 'v11.1'
        e[guard.META] = self.encode(meta)
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'M14 edition'):
            self.verify()

    def test_missing_git_checkout(self):
        self.publish(self.members())
        with self.assertRaisesRegex(guard.Reject, 'Git rev-parse failed'):
            guard.verify_archive(Path(self.tmp.name), self.archive,
                                 expected_commit=self.head, edition='v12')

    def test_same_count_substitution(self):
        e = self.members()
        for path in list(e):
            if path.startswith(guard.MINIS + 'ME18/'):
                e[path.replace('/ME18/', '/ME99/')] = e.pop(path)
        self.publish(e)
        with self.assertRaisesRegex(guard.Reject, 'missing'):
            self.verify()

    def test_wrong_variant(self):
        self.publish(self.members('full'))
        with self.assertRaises(guard.Reject):
            self.verify()


if __name__ == '__main__':
    unittest.main()
