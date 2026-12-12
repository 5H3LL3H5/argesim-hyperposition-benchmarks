"""Independent, offline release-archive gate. Python 3.10+, standard library only.

The approved commit and edition are inputs from the reviewer/CI, never inferred
from archive metadata. No producer module is imported; no archive code executes.
"""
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

try:
    from . import c18_rights_guard
except ImportError:
    import c18_rights_guard

CORE = frozenset((
    'core_bachelor', 'cp2_feldlabor', 'cp2_genauigkeit', 'kavitaet_verlauf',
    'pdes_partitionierung', 'qss_pruefung', 'revisionspruefung',
))
FULL = CORE | frozenset((
    'bildpruefung', 'codano', 'cp2_operatoren', 'cp_dynamik', 'fno_benchmarks',
    'fno_transfer', 'kavitaet_kleingitter', 'kavitaet_vollgitter', 'messplanung',
    'modaloperator', 'operator_vergleich', 'physik_residual', 'transferatlas',
))
MINI_IDS = frozenset((
    'me01_euler_energy_growth', 'me02_rk_convergence_order', 'me03_stability_limits',
    'me04_stiffness', 'me05_newton_convergence', 'me06_dae_constraint_drift',
    'me07_qss_event_sequences', 'me08_quantization_accuracy', 'me09_scheduler_complexity',
    'me10_pdes_synchronization', 'me11_negative_speedups_false_sharing',
    'me12_pde_grid_convergence_mol', 'me13_lbm_d2q9_boundary_conditions',
    'me14_fourier_spectral_truncation', 'me15_elementary_neural_operator',
    'me16_pod_model_reduction', 'me17_kalman_estimation', 'me18_mpc_receding_horizon',
))
LAB_COMPONENTS = (
    'README.md', 'model.py', 'impl.py', 'config/lab_config.json', 'evaluate.py',
    'exercises.md', 'tests/test_lab.py', 'experiments/run_experiment.py',
    'reference/reference_summary.json', 'results/SHA256SUMS', 'figures/generate_figures.py',
)
EDITION_DIR = 'docs/lehrbuch/gesamtausgabe/'
INDEX = EDITION_DIR + 'pakete/Feldpakete.json'
PARTS = EDITION_DIR + 'pakete/'
BUILDER = 'scripts/build_studienbuch.py'
MINIS = 'labs/_mini_experiments/'
META = 'M14_BUILD.json'
SHA = re.compile(r'[0-9a-f]{40}')
CHUNK = 1024 * 1024


class Reject(ValueError):
    """The independently specified release contract is not met."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise Reject(reason)


def unique_object(items: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in items:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def decode(data: bytes | str) -> dict:
    result = json.loads(data, object_pairs_hook=unique_object)
    require(isinstance(result, dict), 'expected a JSON object')
    return result


def git_environment() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0',
               GIT_ALLOW_PROTOCOL='', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    return env


def git(root: Path, *args: str, allow_negative: bool = False) -> bytes | None:
    process = subprocess.run(
        ['git', '--no-replace-objects', '-C', str(root), *args],
        stdin=subprocess.DEVNULL, capture_output=True, env=git_environment(),
        check=False, timeout=60,
    )
    if allow_negative and process.returncode == 1:
        return None
    require(process.returncode == 0, f'Git {args[0]} failed ({process.returncode}): '
            f'{process.stderr.decode(errors="replace").strip()}')
    return process.stdout


def repository_head(root: Path) -> str:
    root = Path(root).resolve()
    actual = Path(os.fsdecode(git(root, 'rev-parse', '--show-toplevel')).strip()).resolve()
    require(actual == root, 'repository root mismatch')
    return commit(root, git(root, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip())


def commit(root: Path, ref: str) -> str:
    require(isinstance(ref, str) and SHA.fullmatch(ref), 'expected full SHA-1 commit ID')
    require(git(root, 'cat-file', '-t', ref) == b'commit\n', 'expected a commit object')
    return ref


def tree(root: Path, ref: str) -> dict[str, str]:
    result = {}
    for entry in git(root, 'ls-tree', '-r', '-z', ref).split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.split(b'\t', 1)
        mode, kind, oid = metadata.decode('ascii').split()
        path = os.fsdecode(name)
        if mode not in ('100644', '100755'):
            require(not path.startswith(('labs/', 'argesim_benchmarks/', 'nsa_devs/',
                                         'docs/lehrbuch/')),
                    f'nonregular Git package input: {path}')
        elif kind == 'blob':
            result[path] = oid
    return result


def blob(root: Path, oid: str) -> bytes:
    return git(root, 'cat-file', 'blob', oid)


def revision(root: Path, items: dict[str, str]) -> str:
    require(BUILDER in items, 'missing Git producer source')
    syntax = ast.parse(blob(root, items[BUILDER]))
    values = [node.value.value for node in syntax.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'REVISION' for t in node.targets)
              and isinstance(node.value, ast.Constant)]
    require(len(values) == 1 and isinstance(values[0], str), 'ambiguous source revision')
    return values[0]


def safe(name: str) -> bool:
    path = PurePosixPath(name)
    return (bool(name) and name != '.' and not path.is_absolute() and '\\' not in name
            and ':' not in name and not any(ord(c) < 32 or ord(c) == 127 for c in name)
            and '..' not in path.parts and path.as_posix() == name)


def visible(path: str) -> bool:
    return all(not p.startswith('.') and p != '__pycache__' for p in path.split('/'))


def oid_bytes(data: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data,
                        usedforsecurity=False).hexdigest()


def topology(root: Path, items: dict[str, str], variant: str, core_all: bool) -> tuple:
    labs = {p.split('/')[1] for p in items
            if re.fullmatch(r'labs/[^_/][^/]*/config/lab_config\.json', p)}
    require(labs == FULL, f'expected the 20 approved labs: {sorted(labs)}')
    minis = {p.split('/')[2] for p in items
             if p.startswith(MINIS) and visible(p) and len(p.split('/')) >= 4}
    require(minis == MINI_IDS, f'expected the 18 approved mini-experiments: {sorted(minis)}')
    selected = FULL if variant == 'full' or core_all else CORE
    mandatory = {f'labs/{lab}/{part}' for lab in selected for part in LAB_COMPONENTS}
    mandatory |= {f'{MINIS}{mini}/{part}' for mini in MINI_IDS
                  for part in ('run.py', 'README.md', 'contract.json', 'SHA256SUMS')}
    mandatory |= {'labs/_shared/field_loader.py', 'labs/_shared/lab_runtime.py',
                  'argesim_benchmarks/__init__.py', 'nsa_devs/__init__.py', INDEX}
    require(mandatory <= items.keys(), f'missing Git contract inputs: {sorted(mandatory - items.keys())}')
    prefixes = tuple(f'labs/{name}/' for name in selected) + (
        'labs/_shared/', MINIS, 'argesim_benchmarks/', 'nsa_devs/')
    raw = {p: oid for p, oid in items.items() if p.startswith(prefixes) and visible(p)}
    catalog = decode(blob(root, items[INDEX]))
    require(bool(catalog), 'empty field catalog')
    required = set()
    for lab in selected:
        cfg = decode(blob(root, items[f'labs/{lab}/config/lab_config.json']))
        require(cfg.get('lab_id') == lab, f'lab identity mismatch: {lab}')
        fields = cfg.get('field_archives')
        require(isinstance(fields, list) and all(isinstance(x, str) for x in fields), 'invalid field list')
        required.update(fields)
    require(required <= catalog.keys(), 'unknown required field')
    fields = catalog if variant == 'full' or core_all else {k: catalog[k] for k in sorted(required)}
    part_names = set()
    for name, record in fields.items():
        require(safe(name) and '/' not in name, f'invalid field name: {name}')
        require(isinstance(record, dict) and set(record) == {'parts', 'size', 'sha256'},
                f'invalid field record: {name}')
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


def compatibility(root: Path, items: dict[str, str], raw: dict[str, str],
                  selected: frozenset[str], variant: str) -> dict[str, str]:
    """Declarative source-to-member contract for the shipped standalone layout.

    This inventory also checks legacy paths used by pruefen.py. It deliberately
    does not ask the producer to build an expected ZIP or return its entry list.
    """
    expected = dict(raw)

    def assign(dest: str, source: str, *, keep: bool = False) -> None:
        require(source in items, f'missing Git compatibility source: {source}')
        if not keep or dest not in expected:
            expected[dest] = items[source]

    def paths(prefix: str):
        return (p for p in sorted(items) if p.startswith(prefix) and visible(p))

    if 'argesim_benchmarks/data/c18_synthetic_traces.csv' in raw:
        notice = 'docs/C18_FIGURE_RECONSTRUCTION.md'
        assign(notice, notice)

    core = 'labs/core_bachelor/'
    direct = {
        'pruefen.py': core + 'experiments/pruefen.py',
        'rechenlabor/revisionspruefung/taktkalender.py': 'labs/revisionspruefung/experiments/taktkalender.py',
        'rechenlabor/c21-idas.json': core + 'reference/c21-idas.json',
        'rechenlabor/rhs_vertrag.cpp': core + 'impl.cpp',
        'daten/qss-extension.csv': core + 'results/qss-extension.csv',
        'rechenlabor/qss-extension.csv': 'labs/qss_pruefung/results/messung/extension.csv'
        if 'labs/qss_pruefung/results/messung/extension.csv' in items else core + 'results/qss-extension.csv',
    }
    for name in ('auditproben', 'grundlagen', 'kapitelproben', 'kapitelvergleich', 'methodenlabor', 'rk4_vertrag'):
        direct[f'rechenlabor/{name}.py'] = core + f'experiments/{name}.py'
    for path in paths(core + 'experiments/beispiele/'):
        if PurePosixPath(path).parent.as_posix() == core + 'experiments/beispiele' and path.endswith('.py'):
            direct['beispiele/' + PurePosixPath(path).name] = path
    replacements = {
        'beispiele/benchmarkbilanz.py': ('Path(__file__).resolve().parents[2] / "results/qss-extension.csv"',
                                        'ROOT / "daten/qss-extension.csv"'),
        'rechenlabor/kapitelvergleich.py': ('HERE.parent / "results/qss-extension.csv"',
                                           'HERE / "qss-extension.csv"'),
        'rechenlabor/auditproben.py': ('Path(__file__).resolve().parents[2] / "cp2_feldlabor/results/rope/rope-metrics.json"',
                                      'ROOT / "rechenlabor/cp2_feldlabor/rope/rope-metrics.json"'),
    }
    for dest, source in direct.items():
        assign(dest, source)
        if dest in replacements:
            old, new = replacements[dest]
            expected[dest] = oid_bytes(blob(root, items[source]).decode('utf-8').replace(old, new).encode('utf-8'))
    for path in sorted(items):
        if (not path.startswith(('argesim_benchmarks/', 'nsa_devs/')) or not visible(path)
                or path.startswith('argesim_benchmarks/experiments/')
                or PurePosixPath(path).suffix not in {'.py', '.cpp', '.hpp', '.h', '.csv', '.json'}):
            continue
        for prefix in ('rechenlabor/qss_pruefung/quellen/', 'rechenlabor/messplanung/projekt/',
                       'rechenlabor/kavitaet_vollgitter/basis/original/', 'rechenlabor/kavitaet_kleingitter/original/'):
            assign(prefix + path, path)
    assign('rechenlabor/qss_pruefung/programme/test_qss_calendar_regressions.py',
           'tests/test_qss_calendar_regressions.py')

    def lab_aliases(lab_names):
        for lab in sorted(lab_names - {'core_bachelor'}):
            for folder in ('experiments', 'results'):
                prefix = f'labs/{lab}/{folder}/'
                for path in paths(prefix):
                    if PurePosixPath(path).name not in {'SHA256SUMS', 'summary.json', 'run_experiment.py'}:
                        assign(f'rechenlabor/{lab}/' + path[len(prefix):], path, keep=True)

    if variant == 'full':
        lab_aliases(selected)
        for path in paths(EDITION_DIR):
            rel = path[len(EDITION_DIR):]
            if not rel.startswith('pakete/') and rel != 'druck/Druckabbildungen.zip':
                assign(rel, path, keep=True)
    else:
        material = 'docs/lehrbuch/studienbuch/material/'
        for path in paths(material):
            if PurePosixPath(path).suffix in {'.csv', '.json', '.npy', '.npz', '.pdf', '.py', '.txt'}:
                assign(path[len(material):], path, keep=True)
        for rel in ('kapitel/16.md', 'lehrbuch_numerische_simulation.md'):
            if EDITION_DIR + rel in items:
                assign(rel, EDITION_DIR + rel)
        for sub in ('qss_pruefung', 'pdes_partitionierung', 'kavitaet_verlauf'):
            for path in paths(EDITION_DIR + 'rechenlabor/' + sub + '/'):
                if PurePosixPath(path).name not in {'D2Q9_Prueffelder.zip', 'Gruppen_QSS34_Prueffelder.zip', 'QSS34_Fortsetzung.zip'}:
                    assign(path[len(EDITION_DIR):], path)
        lab_aliases(frozenset(('cp2_feldlabor', 'cp2_genauigkeit')))
        for path in paths('book/figures/'):
            if re.fullmatch(r'book/figures/band[123]/[^/]+\.svg', path):
                assign(path, path)
    return expected


def blocks(source):
    while chunk := source.read(CHUNK):
        yield chunk


def stream_hash(source) -> str:
    digest = hashlib.sha256()
    for chunk in blocks(source):
        digest.update(chunk)
    return digest.hexdigest()


def file_hash(path: Path) -> str:
    with Path(path).open('rb') as source:
        return stream_hash(source)


def git_blob_hash(archive: zipfile.ZipFile, path: str) -> str:
    info = archive.getinfo(path)
    digest = hashlib.sha1(f'blob {info.file_size}\0'.encode('ascii'), usedforsecurity=False)
    with archive.open(info) as source:
        for chunk in blocks(source):
            digest.update(chunk)
    return digest.hexdigest()


def zip_members(archive: zipfile.ZipFile, *, directories: bool = False) -> set[str]:
    names = set()
    files = set()
    for info in archive.infolist():
        name = info.filename
        require(name not in names, f'duplicate member: {name}')
        names.add(name)
        require(info.orig_filename == name and safe(name.rstrip('/') if info.is_dir() else name),
                f'unsafe archive member: {name!r}')
        require(not info.flag_bits & 1, f'encrypted member: {name}')
        mode = stat.S_IFMT(info.external_attr >> 16)
        if info.is_dir():
            require(directories and mode in (0, stat.S_IFDIR), f'unexpected directory: {name}')
        else:
            require(mode in (0, stat.S_IFREG), f'nonregular member: {name}')
            files.add(name)
    return files


def mini_checksums(archive: zipfile.ZipFile, names: set[str]) -> None:
    for mini in sorted(MINI_IDS):
        prefix = MINIS + mini + '/'
        contract = decode(archive.read(prefix + 'contract.json'))
        require(contract.get('mini_experiment_id') == mini, f'mini identity mismatch: {mini}')
        sums = {}
        for line in archive.read(prefix + 'SHA256SUMS').decode('utf-8').splitlines():
            match = re.fullmatch(r'([0-9a-f]{64}) [ *](.+)', line)
            require(match is not None, f'invalid mini checksum line: {mini}')
            digest, rel = match.groups()
            require(safe(rel) and rel not in sums, f'invalid mini checksum path: {mini}/{rel}')
            sums[rel] = digest
        expected = {p[len(prefix):] for p in names if p.startswith(prefix) and p != prefix + 'SHA256SUMS'}
        require(set(sums) == expected, f'incomplete mini checksums: {mini}')
        for rel, digest in sums.items():
            with archive.open(prefix + rel) as source:
                require(stream_hash(source) == digest, f'mini checksum mismatch: {mini}/{rel}')


def verify_archive(root: Path, archive: Path, *, expected_commit: str, edition: str,
                   variant: str = 'core', core_all: bool = False, allow_ancestor: bool = False,
                   manifest: Path | None = None, require_edition_metadata: bool = False) -> dict:
    """Validate byte identity, inventory, nested fields and explicit release policy."""
    root, archive = Path(root).resolve(), Path(archive)
    require(variant in ('core', 'full') and type(core_all) is bool
            and not (variant == 'full' and core_all), 'invalid variant')
    repository_head(root)
    expected = commit(root, expected_commit)
    items = tree(root, expected)
    try:
        c18_rights_guard.check_tree(items)
    except c18_rights_guard.RightsReject as error:
        raise Reject(str(error)) from error
    require(isinstance(edition, str) and bool(edition), 'expected explicit edition')
    require(revision(root, items) == edition, 'trusted source edition mismatch')
    if manifest is not None:
        record = decode(Path(manifest).read_bytes())
        require(record.get('edition') == edition, 'manifest edition mismatch')
        require(isinstance(record.get('outputs_sha256'), dict) and
                record['outputs_sha256'].get(archive.name) == file_hash(archive),
                'manifest archive hash mismatch')
    selected, minis, raw, fields = topology(root, items, variant, core_all)
    expected_members = compatibility(root, items, raw, selected, variant)
    with zipfile.ZipFile(archive) as package:
        names = zip_members(package)
        missing = (set(expected_members) | {META, INDEX}) - names
        require(not missing, f'missing {len(missing)} required members: {sorted(missing)}')
        meta = decode(package.read(META))
        require(set(meta) in ({'schema_version', 'commit', 'variant', 'core_all'},
                             {'schema_version', 'commit', 'variant', 'core_all', 'edition'}),
                'unexpected M14 metadata keys')
        require(type(meta['schema_version']) is int and meta['schema_version'] == 1
                and meta['variant'] == variant and meta['core_all'] is core_all, 'wrong M14 metadata')
        require(not require_edition_metadata or 'edition' in meta, 'M14 edition is required')
        if 'edition' in meta:
            require(meta['edition'] == edition, 'M14 edition mismatch')
        declared = commit(root, meta['commit'])
        if declared != expected:
            require(allow_ancestor, 'M14 commit differs from expected commit')
            require(git(root, 'merge-base', '--is-ancestor', declared, expected, allow_negative=True)
                    is not None, 'M14 commit is not an ancestor')
            old = tree(root, declared)
            require(revision(root, old) == edition, 'M14 source edition mismatch')
            require(old[BUILDER] == items[BUILDER], 'M14 producer source changed')
            old_selected, old_minis, old_raw, old_fields = topology(root, old, variant, core_all)
            require(old_selected == selected and old_minis == minis and old_fields == fields
                    and compatibility(root, old, old_raw, old_selected, variant) == expected_members,
                    'M14 commit has different package inputs')
        require(decode(package.read(INDEX)) == fields, 'field index differs from trusted Git catalog')
        for path, oid in sorted(expected_members.items()):
            require(git_blob_hash(package, path) == oid, f'Git blob mismatch: {path}')
        mini_checksums(package, names)
        expanded = set()
        for name, record in sorted(fields.items()):
            digest = hashlib.sha256()
            size = 0
            with tempfile.TemporaryFile() as joined:
                for part in record['parts']:
                    with package.open(PARTS + part) as source:
                        for chunk in blocks(source):
                            digest.update(chunk)
                            size += len(chunk)
                            joined.write(chunk)
                require(size == record['size'] and digest.hexdigest() == record['sha256'],
                        f'field concatenation mismatch: {name}')
                with zipfile.ZipFile(joined) as nested:
                    inner_names = zip_members(nested, directories=True)
                    for member in sorted(inner_names):
                        require(member.startswith('rechenlabor/'), f'invalid field member: {member}')
                        if variant == 'full':
                            require(member not in expanded and member not in expected_members
                                    and member in names, f'missing or colliding expanded field: {member}')
                            expanded.add(member)
                            with nested.open(member) as a, package.open(member) as b:
                                require(stream_hash(a) == stream_hash(b), f'expanded field differs: {member}')
                        else:
                            with nested.open(member) as source:
                                stream_hash(source)  # Reads through the nested CRC checks.
        extra = names - set(expected_members) - {META, INDEX} - expanded
        require(not extra, f'unexpected archive members: {sorted(extra)}')
        try:
            c18_rights_guard.check_zip(package)
        except c18_rights_guard.RightsReject as error:
            raise Reject(str(error)) from error
        # Every regular member has now been streamed and CRC-checked exactly in
        # its content category. No extraction and no repeated whole-ZIP scan.
    return {'commit': declared, 'expected_commit': expected, 'edition': edition,
            'edition_metadata': 'explicit' if 'edition' in meta else 'derived-from-git-schema-1',
            'variant': variant, 'core_all': core_all, 'labs': len(selected), 'minis': len(minis),
            'field_archives': len(fields), 'field_parts': sum(len(r['parts']) for r in fields.values()),
            'expanded_members': len(expanded), 'members': len(names)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--expected-commit', required=True)
    parser.add_argument('--edition', required=True)
    parser.add_argument('--variant', choices=('core', 'full'), default='core')
    parser.add_argument('--core-all', action='store_true')
    parser.add_argument('--allow-ancestor', action='store_true')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--require-edition-metadata', action='store_true')
    args = parser.parse_args(argv)
    try:
        result = verify_archive(
            args.repo, args.archive, expected_commit=args.expected_commit, edition=args.edition,
            variant=args.variant, core_all=args.core_all, allow_ancestor=args.allow_ancestor,
            manifest=args.manifest, require_edition_metadata=args.require_edition_metadata,
        )
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, SyntaxError,
            subprocess.TimeoutExpired, zipfile.BadZipFile, EOFError) as exc:
        print(json.dumps({'status': 'FAIL', 'reason': str(exc)}, sort_keys=True))
        return 1
    print(json.dumps({'status': 'PASS', **result}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
