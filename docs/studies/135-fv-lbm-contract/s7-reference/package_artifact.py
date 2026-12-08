#!/usr/bin/env python3
"""Package the local reference and its evidence. No network/Git operations."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
NAME='ARGESIM_S7_Referenzprototyp_2026-12-08.zip'


def files():
    return sorted(p for p in ROOT.rglob('*') if p.is_file()
                  and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.zip')
                  and p.name != 'SHA256SUMS')


def main():
    verdict=json.loads((ROOT/'results/test_results.json').read_text())
    if verdict['status']!='PASS':
        raise SystemExit('Refuse to package a failing result as an accepted reference.')
    source=json.loads((ROOT/'sources/PROVENANCE.json').read_text())
    for path,key in [('LIFTING_AND_OPTIMAL_RECONSTRUCTION.md','LIFTING_AND_OPTIMAL_RECONSTRUCTION'),
                     ('test_fv_lbm_contract.py','test_fv_lbm_contract')]:
        data=(ROOT/'sources'/path).read_bytes()
        git_blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if git_blob!=source['source_blobs'][key]:
            raise SystemExit('Pinned source bytes changed: '+path)
    comp=json.loads((ROOT/'results/baseline_comparison.json').read_text())
    manifest={'artifact':'ARGESIM isolated S7 reference','date':'2026-12-08',
              'study_merge_commit':source['merge_commit'],'test_verdict':verdict['status'],
              'tests':verdict['tests'],'counts_by_suite':verdict['counts_by_suite'],
              'comparison_rows':len(comp['rows']),
              'comparison_fallbacks':sum(r['status']=='FALLBACK' for r in comp['rows']),
              'runtime_sha256':hashlib.sha256((ROOT/'s7_reference.py').read_bytes()).hexdigest(),
              'source_provenance':'sources/PROVENANCE.json',
              'environment':verdict['environment'],
              'coverage':'KIN-27-01/02 and OPT-01/02/03/04; local only',
              'excluded':'No CFD, training, repository mutations, external messages, or gate changes.',
              'integrity':'SHA256SUMS covers every packaged file except SHA256SUMS itself.'}
    (ROOT/'ARTIFACT_MANIFEST.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')
    items=files()
    checksum=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(ROOT).as_posix()+'\n' for p in items)
    (ROOT/'SHA256SUMS').write_text(checksum)
    items.append(ROOT/'SHA256SUMS')
    archive=ROOT.parent/NAME
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path in sorted(items):
            info=zipfile.ZipInfo('s7-reference/'+path.relative_to(ROOT).as_posix(),(2026,12,8,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED; info.external_attr=0o100644<<16
            z.writestr(info,path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for line in checksum.splitlines():
            expected,path=line.split('  ',1)
            assert hashlib.sha256(z.read('s7-reference/'+path)).hexdigest()==expected
        assert len(z.namelist())==len(items)
    print(json.dumps({'archive':str(archive),'files':len(items),'bytes':archive.stat().st_size,
                      'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))


if __name__=='__main__':
    main()
