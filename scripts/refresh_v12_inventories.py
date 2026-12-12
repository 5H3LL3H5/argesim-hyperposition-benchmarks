"""Regenerate/check current TeX inventories, retaining the historical base contract.

Section blocks run from a heading through the byte before the next heading;
listing blocks include begin/end delimiters, stripped as in the original ledger.
Line endpoints are inclusive. All SHA-256 values bind those exact bytes.
The pinned prior ledger supplies editorial listing kinds, never candidate data.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = 'docs/quality/didactic_excellence/v12'
BASE = 'fd16647b3a08f2453e329d3e4bba21eb95228bbb'
SEED = 'c2bb9a78466e92dddba3d5aee6a6769ca6d04be7'
HEADINGS = re.compile(r'^\\(?:chapter|section|subsection|subsubsection)\*?(?:\[[^\n]*\])?\{', re.MULTILINE)
LISTINGS = re.compile(r'\\begin\{(algorithmus|argesimlisting|lstlisting)\}')


def git_text(root, rev, path):
    return subprocess.check_output(['git', 'show', f'{rev}:{path}'], cwd=root).decode('ascii')


def digest(text):
    return hashlib.sha256(text.encode('ascii')).hexdigest()


def blocks(text, kind):
    found = list((HEADINGS if kind == 'section' else LISTINGS).finditer(text))
    result = []
    for i, match in enumerate(found):
        start = match.start()
        end = (found[i+1].start() if i+1 < len(found) else len(text)) if kind == 'section' else text.index(r'\end{' + match.group(1) + '}', match.end()) + len(r'\end{' + match.group(1) + '}')
        body = text[start:end]
        row = {'line': text.count('\n', 0, start)+1,
               'end_line': text.count('\n', 0, end-1)+1,
               'sha256': digest(body if kind == 'section' else body.strip())}
        if kind == 'section':
            pos = match.end()
            depth = 1
            stop = pos
            while depth:
                if stop >= len(text):
                    raise ValueError('Unclosed heading')
                if text[stop] == '{':
                    depth += 1
                if text[stop] == '}':
                    depth -= 1
                stop += 1
            row.update(heading=text[pos:stop-1], anchors=';'.join(re.findall(r'\\label\{([^}]+)\}', body)))
        else:
            row['form'] = match.group(1)
        result.append(row)
    return result


def generate(root, kind, overrides=None, revision=None):
    overrides = overrides or {}
    relative = f'{DIRECTORY}/{kind}-inventory.csv'
    seed = list(csv.DictReader(io.StringIO(git_text(root, SEED, relative))))
    by_path = defaultdict(list)
    for row in seed:
        by_path[row['path']].append(row)
    output = []
    for path, old_rows in by_path.items():
        historical = blocks(git_text(root, BASE, path), kind)
        by_line = {str(row['line']): row for row in historical}
        for old in old_rows:
            if old['base_line']:
                actual = by_line[old['base_line']]
                if actual['sha256'] != old['base_sha256']:
                    raise ValueError(f'Historical base hash mismatch: {path}:{old["base_line"]}')
        source = git_text(root, revision, path) if revision else (root/path).read_text(encoding='ascii')
        current = blocks(overrides.get(path, source), kind)
        if kind == 'listing' and len(current) != len(old_rows):
            raise ValueError(f'Listing count changed: editorial classification needed: {path}')
        seen = defaultdict(int)
        for index, item in enumerate(current):
            if kind == 'section':
                key = item['heading']
                occurrence = seen[key]
                seen[key] += 1
                matches = [r for r in old_rows if r['heading'] == key]
                old = matches[occurrence] if occurrence < len(matches) else None
            else:
                old = old_rows[index]
                if old['form'] != item['form']:
                    raise ValueError(f'Listing order changed: {path}')
            base_line = old['base_line'] if old else ''
            baseline = by_line[base_line] if base_line else None
            base_hash = baseline['sha256'] if baseline else ''
            identical = base_hash == item['sha256']
            row = {'path':path}
            if kind == 'section':
                row.update(heading=item['heading'], anchors=item['anchors'])
            else:
                row.update(form=item['form'], kind=old['kind'])
            row.update(base_line=base_line, candidate_line=item['line'],
                       base_sha256=base_hash, candidate_sha256=item['sha256'],
                       status=('BYTE_IDENTICAL' if kind == 'section' else 'CODE_BYTES_PRESERVED') if identical else 'SOURCE_DELTA_REVIEW_PENDING',
                       base_end_line=baseline['end_line'] if baseline else '', candidate_end_line=item['end_line'])
            output.append(row)
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(output[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(output)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--revision', help='Read candidate TeX from this exact Git revision (e.g. HEAD)')
    args = parser.parse_args()
    for kind in ('section', 'listing'):
        expected = generate(ROOT, kind, revision=args.revision)
        path = ROOT/DIRECTORY/f'{kind}-inventory.csv'
        if args.check:
            if path.read_text(encoding='ascii') != expected:
                raise SystemExit(f'STALE {path}: candidate lines, boundaries, hashes or coverage differ')
        else:
            path.write_text(expected, encoding='ascii')
        print(f'{kind}: {len(list(csv.DictReader(io.StringIO(expected))))} current blocks verified')


if __name__ == '__main__':
    main()
