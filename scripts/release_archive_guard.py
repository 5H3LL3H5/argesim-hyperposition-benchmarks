"""Independent Git-backed offline archive acceptance (stdlib only)."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

CORE = frozenset((
    'core_bachelor', 'cp2_feldlabor', 'cp2_genauigkeit', 'kavitaet_verlauf',
    'pdes_partitionierung', 'qss_pruefung', 'revisionspruefung',
))
INDEX = 'docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json'
PARTS = INDEX.rsplit('/', 1)[0] + '/'
BUILDER = 'scripts/build_studienbuch.py'
MINIS = 'labs/_mini_experiments/'
META = 'M14_BUILD.json'
SHA = re.compile(r'[0-9a-f]{40}')
CHUNK = 1024 * 1024


class Reject(ValueError):
    """An archive fails its independently specified contract."""


def require(condition, reason):
    if not condition:
        raise Reject(reason)


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def decode(data):
    return json.loads(data, object_pairs_hook=unique_object)


def git(root, *args, allow_negative=False):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', GIT_TERMINAL_PROMPT='0')
    p = subprocess.run(['git', '--no-replace-objects', '-c', f'safe.directory={root}', '-C', str(root), *args],
                       stdin=subprocess.DEVNULL, capture_output=True, env=env, check=False)
    if allow_negative and p.returncode == 1:
        return None
    require(p.returncode == 0, f'Git {args[0]} failed ({p.returncode}): '
            f'{p.stderr.decode(errors="replace").strip()}')
    return p.stdout


def commit(root, ref):
    require(isinstance(ref, str) and SHA.fullmatch(ref), 'expected full SHA-1 commit ID')
    value = git(root, 'rev-parse', '--verify', ref + '^{commit}').decode().strip()
    require(value == ref, 'not a commit object')
    return value


def tree(root, ref):
    result = {}
    for entry in git(root, 'ls-tree', '-r', '-z', ref).split(b'\0'):
        if not entry:
            continue
        meta, name = entry.split(b'\t', 1)
        mode, kind, oid = meta.decode('ascii').split()
        path = os.fsdecode(name)
        if kind == 'blob' and mode in ('100644', '100755'):
            result[path] = oid
    return result


def blob(root, oid):
    return git(root, 'cat-file', 'blob', oid)


def revision(root, items):
    syntax = ast.parse(blob(root, items[BUILDER]))
    values = [node.value.value for node in syntax.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'REVISION' for t in node.targets)
              and isinstance(node.value, ast.Constant)]
    require(len(values) == 1 and isinstance(values[0], str), 'ambiguous source revision')
    return values[0]


def safe(name):
    path = PurePosixPath(name)
    return (bool(name) and not path.is_absolute() and '\\' not in name
            and ':' not in name and not any(ord(c) < 32 for c in name)
            and '..' not in path.parts and path.as_posix() == name)


def visible(path):
    return all(not p.startswith('.') and p != '__pycache__' for p in path.split('/'))


def topology(root, items, variant, core_all):
    labs = {p.split('/')[1] for p in items if re.fullmatch(r'labs/[^_/][^/]*/config/lab_config\.json', p)}
    require(len(labs) == 20 and CORE <= labs, f'expected 20 canonical labs: {sorted(labs)}')
    minis = {p.split('/')[2] for p in items if re.fullmatch(r'labs/_mini_experiments/[^/]+/run\.py', p)}
    require(len(minis) == 18, f'expected 18 mini entry points: {sorted(minis)}')
    selected = labs if variant == 'full' or core_all else CORE
    prefixes = tuple(f'labs/{name}/' for name in selected) + (
        'labs/_shared/', MINIS, 'argesim_benchmarks/', 'nsa_devs/')
    raw = {p: oid for p, oid in items.items() if p.startswith(prefixes) and visible(p)}
    require(INDEX in items, 'missing Git field index')
    catalog = decode(blob(root, items[INDEX]))
    require(isinstance(catalog, dict) and bool(catalog), 'invalid field catalog')
    required = set()
    for lab in selected:
        cfg = decode(blob(root, items[f'labs/{lab}/config/lab_config.json']))
        fields = cfg['field_archives']
        require(isinstance(fields, list) and all(isinstance(x, str) for x in fields), 'invalid field list')
        required.update(fields)
    require(required <= catalog.keys(), 'unknown required field')
    fields = catalog if variant == 'full' or core_all else {k: catalog[k] for k in required}
    part_names = set()
    for name, record in fields.items():
        require(safe(name) and '/' not in name, f'invalid field name {name}')
        parts = record['parts']
        require(isinstance(parts, list) and bool(parts), f'empty field: {name}')
        require(type(record['size']) is int and record['size'] > 0 and
                isinstance(record['sha256'], str) and re.fullmatch(r'[0-9a-f]{64}', record['sha256']),
                f'invalid field metadata: {name}')
        for part in parts:
            require(isinstance(part, str) and safe(part) and '/' not in part, 'invalid field part')
            path = PARTS + part
            require(path in items and path not in part_names, f'missing or duplicate Git field part: {path}')
            part_names.add(path)
            raw[path] = items[path]
    return selected, minis, raw, fields


def blocks(source):
    while chunk := source.read(CHUNK):
        yield chunk


def file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in blocks(source):
            digest.update(chunk)
    return digest.hexdigest()


def verify_archive(root, archive, *, expected_commit, edition, variant='core',
                   core_all=False, allow_ancestor=False, manifest=None):
    """Require trusted source/edition; metadata is evidence, never the oracle."""
    root, archive = Path(root).resolve(), Path(archive)
    require(variant in ('core', 'full') and not (variant == 'full' and core_all), 'invalid variant')
    require(Path(os.fsdecode(git(root, 'rev-parse', '--show-toplevel')).strip()).resolve() == root,
            'repository root mismatch')
    expected = commit(root, expected_commit)
    expected_tree = tree(root, expected)
    require(revision(root, expected_tree) == edition, 'trusted source edition mismatch')
    if manifest is not None:
        record = decode(Path(manifest).read_bytes())
        require(record['edition'] == edition, 'manifest edition mismatch')
        require(record['outputs_sha256'].get(archive.name) == file_hash(archive), 'manifest archive hash mismatch')
    selected, minis, raw, fields = topology(root, expected_tree, variant, core_all)
    with zipfile.ZipFile(archive) as z:
        names = set()
        for info in z.infolist():
            name = info.filename
            require(not info.is_dir() and safe(name) and info.orig_filename == name,
                    f'unsafe archive member: {name!r}')
            require(stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG), f'nonregular member: {name}')
            require(name not in names, f'duplicate member: {name}')
            names.add(name)
        missing = (set(raw) | {META, INDEX, 'pruefen.py'}) - names
        require(not missing, f'missing {len(missing)} required members: {sorted(missing)}')
        actual_labs = {p.split('/')[1] for p in names if p.startswith('labs/') and p.count('/') >= 2
                       and not p.split('/')[1].startswith('_')}
        require(actual_labs == selected, f'wrong standard lab set: {sorted(actual_labs)}')
        actual_minis = {p.split('/')[2] for p in names if p.startswith(MINIS) and p.count('/') >= 3}
        require(actual_minis == minis, f'wrong mini set: {sorted(actual_minis)}')
        actual_raw = {p for p in names if p.startswith(('labs/', 'argesim_benchmarks/', 'nsa_devs/', PARTS))
                      and p != INDEX}
        require(actual_raw == set(raw), f'unexpected canonical members: {sorted(actual_raw - set(raw))}')
        meta = decode(z.read(META))
        require(type(meta['schema_version']) is int and meta['schema_version'] == 1 and
                meta['variant'] == variant and meta['core_all'] is core_all, 'wrong M14 metadata')
        if 'edition' in meta:
            require(meta['edition'] == edition, 'M14 edition mismatch')
        declared = commit(root, meta['commit'])
        if declared != expected:
            require(allow_ancestor, 'M14 commit differs from expected commit')
            require(git(root, 'merge-base', '--is-ancestor', declared, expected, allow_negative=True)
                    is not None, 'M14 commit is not an ancestor')
            old = tree(root, declared)
            require(revision(root, old) == edition, 'M14 source edition mismatch')
            require(topology(root, old, variant, core_all) == (selected, minis, raw, fields),
                    'M14 commit has different canonical package inputs')
        require(decode(z.read(INDEX)) == fields, 'field index differs from trusted Git catalog')
        require(raw['labs/core_bachelor/experiments/pruefen.py'] ==
                git_blob_hash(z, 'pruefen.py'), 'root pruefen.py differs from Git')
        for path, oid in sorted(raw.items()):
            require(git_blob_hash(z, path) == oid, f'Git blob mismatch: {path}')
        expanded = set()
        for name, record in sorted(fields.items()):
            digest = hashlib.sha256()
            size = 0
            with tempfile.TemporaryFile() as joined:
                for part in record['parts']:
                    with z.open(PARTS + part) as source:
                        for chunk in blocks(source):
                            digest.update(chunk)
                            size += len(chunk)
                            joined.write(chunk)
                require(size == record['size'] and digest.hexdigest() == record['sha256'],
                        f'field concatenation mismatch: {name}')
                with zipfile.ZipFile(joined) as nested:
                    inner_names = set()
                    for info in nested.infolist():
                        member = info.filename
                        if info.is_dir():
                            require(safe(member.rstrip('/')), f'unsafe field directory: {member}')
                            continue
                        require(safe(member) and info.orig_filename == member and member not in inner_names,
                                f'invalid field entry: {member}')
                        inner_names.add(member)
                        if variant == 'full':
                            require(member.startswith('rechenlabor/') and member not in expanded
                                    and member in names, f'missing or duplicate expanded field: {member}')
                            expanded.add(member)
                            with nested.open(info) as a, z.open(member) as b:
                                require(stream_hash(a) == stream_hash(b), f'expanded field differs: {member}')
                        else:
                            with nested.open(info) as a:
                                stream_hash(a)
        require(z.testzip() is None, 'ZIP CRC mismatch')
    return {'commit': declared, 'expected_commit': expected, 'edition': edition,
            'variant': variant, 'labs': len(selected), 'minis': len(minis),
            'field_parts': sum(len(r['parts']) for r in fields.values()), 'members': len(names)}


def git_blob_hash(z, path):
    info = z.getinfo(path)
    digest = hashlib.sha1(f'blob {info.file_size}\0'.encode('ascii'), usedforsecurity=False)
    with z.open(info) as source:
        for chunk in blocks(source):
            digest.update(chunk)
    return digest.hexdigest()


def stream_hash(source):
    digest = hashlib.sha256()
    for chunk in blocks(source):
        digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--expected-commit', required=True)
    parser.add_argument('--edition', required=True)
    parser.add_argument('--variant', choices=('core', 'full'), default='core')
    parser.add_argument('--core-all', action='store_true')
    parser.add_argument('--allow-ancestor', action='store_true')
    parser.add_argument('--manifest', type=Path)
    a = parser.parse_args()
    try:
        result = verify_archive(a.repo, a.archive, expected_commit=a.expected_commit,
                                edition=a.edition, variant=a.variant, core_all=a.core_all,
                                allow_ancestor=a.allow_ancestor, manifest=a.manifest)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        print(f'FAIL: {exc}')
        return 1
    print('PASS: ' + json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
