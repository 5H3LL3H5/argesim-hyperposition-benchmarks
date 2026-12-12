"""Current-source inventory guards, including deliberately stale negative probes."""
import csv
import io

from scripts.refresh_v12_inventories import DIRECTORY, ROOT, blocks, generate


def test_current_inventories_bind_exact_lines_boundaries_and_hashes():
    for kind in ('section', 'listing'):
        assert (ROOT / DIRECTORY / f'{kind}-inventory.csv').read_text() == generate(ROOT, kind)


def test_inserted_paragraph_invalidates_both_stale_inventories():
    path = 'book/canonical/band2/ch12_ode_solver_adaptiv.tex'
    original = (ROOT / path).read_text()
    altered = original.replace(r'\label{subsec:II_2_fsal}',
                               '\\label{subsec:II_2_fsal}\n\nInserted paragraph.\n', 1)
    assert altered != original
    for kind in ('section', 'listing'):
        stored = (ROOT / DIRECTORY / f'{kind}-inventory.csv').read_text()
        assert stored != generate(ROOT, kind, {path: altered})
    before, after = [blocks(text, 'section') for text in (original, altered)]
    affected = next(i for i, row in enumerate(before) if 'subsec:II_2_fsal' in row['anchors'])
    assert before[affected]['line'] == after[affected]['line']
    assert before[affected]['sha256'] != after[affected]['sha256']
    assert before[affected]['end_line'] != after[affected]['end_line']


def test_new_dortmund_anchors_are_covered_once():
    rows = list(csv.DictReader(io.StringIO(generate(ROOT, 'section'))))
    for anchor in ('subsec:III_5_dfg_dof_probe', 'par:III_5_dfg_exitcode', 'ex:III_5_dfg_druckkraft'):
        matches = [row for row in rows if anchor in row['anchors'].split(';')]
        assert len(matches) == 1
        row = matches[0]
        lines = (ROOT / row['path']).read_text().splitlines()
        block = lines[int(row['candidate_line'])-1:int(row['candidate_end_line'])]
        assert any(r'\label{' + anchor + '}' in line for line in block)
