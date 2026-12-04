# ruff: noqa: E402, E701, E702, F401, F403, F405
"""Offline verification of all archived outputs; no raw training simulation required."""
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent
_LAB_EXP = _SRC_DIR.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))
if len(_LAB_EXP.parents) >= 3 and (_LAB_EXP.parents[2] / 'argesim_benchmarks').is_dir():
    _REPO_ROOT = str(_LAB_EXP.parents[2])
    if _REPO_ROOT not in sys.path:
        sys.path.insert(0, _REPO_ROOT)


def _run_checks():
    import json
    import numpy as np
    from gemeinsam import Cavity, DATA, METHODS, N, RE, TEST, compare, readcsv
    from operatoren import KINDS, infer
    r=readcsv(DATA/'methodenmatrix_voll.csv')
    def by(f):return [q for q in r if q['familie']==f]
    for typ in ('QSS Komponente','QSS POD','QSS Korrektur'):
        assert set(a['verfahren'].split()[0] for a in by(typ))==set(METHODS)
    for typ in ('Operator direkt','Operator korrektur'):
        assert set(a['verfahren'] for a in by(typ))==set(KINDS)
    for row in r:
        assert float(row['cpu_s'])>=0 and float(row['wand_s'])>=0
        for name in ('lbm_rel_max','lbm_lokal_max_U','ns_rel_max','ns_lokal_max_U','zeit_rel_max','zeit_lokal_max_U'):
            if row[name]:assert np.isfinite(float(row[name])),(row['verfahren'],name)
        if int(row['zeitpunkte'])<7:assert not row['budget_d2q9'] and not row['amortisation_anfragen']
    refs=np.load(DATA/'testreferenzen.npz');assert np.array_equal(refs['steps'],TEST);target=refs['lbm']
    assert target.shape==(7,257,257,2) and np.min(refs['rho'])>0
    assert np.all(target[:,-1,:,0]==1.) and np.all(target[:,-1,:,1]==0.)
    c=Cavity(N,RE);sn=[c.field(z) for z in refs['ns_z']];co=np.load(DATA/'operatoren/feld_physik_D2Q9_65.npz')['u']
    checks=0
    for rec in by('QSS Gruppe'):
        a,b=rec['verfahren'].split();order=int(a[-1]);q=float(b.split('=')[1]);xs=np.load(DATA/f'gruppe_{order}_{q}.npz')['z']
        v=[c.field(z) for z in xs]
        for field,key in ((sn,'ns'),(target,'lbm')):
            rel,mx=np.max([compare(vi,ri) for vi,ri in zip(v,field)],axis=0)
            assert abs(rel-float(rec[key+'_rel_max']))<2e-12 and abs(mx-float(rec[key+'_lokal_max_U']))<2e-12;checks+=1
    for t in ('direkt','korrektur'):
        v=np.load(DATA/f'operatoren/basis_{t}.npy',mmap_mode='r')
        for kind in KINDS:
            e=next(a for a in by('Operator '+t) if a['verfahren']==kind)
            p=dict(np.load(DATA/f'operatoren/{t}_{kind}.npz'));pred=infer(kind,p,[(RE,k) for k in TEST],v)
            if t=='korrektur':pred+=co
            else:pred[:,-1,:,:]=[1,0]
            sample=np.load(DATA/f'operatoren/feld_{t}_{kind}.npz')['u']
            assert np.max(abs(pred-sample))<2e-7
            mx=np.max([compare(a,b) for a,b in zip(pred,target)],axis=0)
            assert np.max(abs(mx-np.array([float(e['lbm_rel_max']),float(e['lbm_lokal_max_U'])])))<3e-7;checks+=1
    from galerkin import Model
    model=Model(dict(np.load(DATA/'galerkin_basis.npz')),RE)
    np.load(DATA/'galerkin_zeitreferenz.npz')['a']
    lift=np.load(DATA/'qss_korrektur/modell.npz')
    for typ in ('QSS POD','QSS Korrektur'):
        for e in by(typ):
            m=e['verfahren'].split()[0]
            if not int(e['zeitpunkte']):continue
            if typ=='QSS POD':
                a=np.load(DATA/f'rom_qss/{m}_q0.003.npz')['a']
                vf=[model.field(q) for q in a]
            else:
                ob=json.loads((DATA/f'qss_korrektur/{m}.json').read_text())['observations']
                vf=[c.field(b+z['a']*lift['phi']) for b,z in zip(lift['bases'],ob)]
            val=np.max([compare(v,t) for v,t in zip(vf,target)],axis=0)
            assert np.allclose(val,[float(e['lbm_rel_max']),float(e['lbm_lokal_max_U'])],rtol=2e-13,atol=1e-12);checks+=1
    for mode in ('direkt','korrektur'):
        item=by('2D-Fourieroperator '+mode)[0]
        a=np.load(DATA/'raum_fourier'/(mode+'_felder.npz'))['u']
        import raum_fourier as spatial
        params=np.load(DATA/'raum_fourier'/(mode+'.npz'))
        assert np.array_equal(params['lift'],spatial.w) and np.array_equal(params['bias'],spatial.bias)
        for j,k in enumerate(TEST):
            z,b=spatial.datafeatures(RE,k,mode=='korrektur',base_field=co[j])
            reconstructed=spatial.reconstruct(params['weights'],z,b)
            assert np.max(np.abs(reconstructed-a[j]))<3e-5
        mm=np.max([compare(x,y) for x,y in zip(a,target)],axis=0)
        assert np.max(abs(mm-[float(item['lbm_rel_max']),float(item['lbm_lokal_max_U'])]))<4e-7;checks+=1
    for mode in ('direkt','korrektur'):
        basis=np.load(DATA/f'operatoren/basis_{mode}.npy',mmap_mode='r')
        for row in by('Zeitblind '+mode):
            kind=row['verfahren'];weights=dict(np.load(DATA/f'zeitblind/{mode}_{kind}.npz'))
            pred=infer(kind,weights,[(RE,k) for k in TEST],basis)
            if mode=='korrektur':pred+=co
            else:pred[:,-1]=[1,0]
            mx=np.max([compare(a,b) for a,b in zip(pred,target)],axis=0)
            assert np.allclose(mx,[float(row['lbm_rel_max']),float(row['lbm_lokal_max_U'])],atol=3e-7,rtol=1e-10);checks+=1
    print(f'{len(r)} Methoden-Konfigurationen kontrolliert. {checks} gespeicherte Feld- oder Rekonstruktionsvergleiche bestanden.')


def main():
    _UNPACKED_VOLL = (
        _LAB_EXP.parents[2] / 'rechenlabor' / 'kavitaet_vollgitter'
        if len(_LAB_EXP.parents) >= 3
        else None
    )
    if (_LAB_EXP / 'daten' / 'methodenmatrix_voll.csv').is_file() and (_LAB_EXP / 'basis' / 'zeitkerne.npz').is_file():
        _run_checks()
        return
    if (
        _UNPACKED_VOLL is not None
        and (_UNPACKED_VOLL / 'daten' / 'methodenmatrix_voll.csv').is_file()
        and (_UNPACKED_VOLL / 'basis' / 'zeitkerne.npz').is_file()
    ):
        prev_data = os.environ.get('KAV_DATA')
        prev_basis = os.environ.get('KAV_BASIS')
        os.environ['KAV_DATA'] = str(_UNPACKED_VOLL / 'daten')
        os.environ['KAV_BASIS'] = str(_UNPACKED_VOLL / 'basis')
        try:
            _run_checks()
        finally:
            if prev_data is None:
                os.environ.pop('KAV_DATA', None)
            else:
                os.environ['KAV_DATA'] = prev_data
            if prev_basis is None:
                os.environ.pop('KAV_BASIS', None)
            else:
                os.environ['KAV_BASIS'] = prev_basis
        return
    from labs._shared import field_loader

    archives = (
        'Kavitaet_Vollgitter_Felder.zip',
        'Kavitaet_Referenz_und_Galerkinbasis.zip',
        'Kavitaet_Operatorfelder_direkt.zip',
        'Kavitaet_Operatorfelder_Korrektur.zip',
        'Kavitaet_basis_direkt.zip',
        'Kavitaet_basis_korrektur.zip',
    )
    prefix = 'rechenlabor/kavitaet_vollgitter/'
    with tempfile.TemporaryDirectory(prefix='kav_voll_') as tmp:
        stage = Path(tmp)
        results_daten = _LAB_EXP.parent / 'results' / 'daten'
        if results_daten.is_dir():
            shutil.copytree(results_daten, stage / 'daten', dirs_exist_ok=True)
        legacy_csv = (
            _LAB_EXP.parents[2]
            / 'docs/lehrbuch/gesamtausgabe/rechenlabor/kavitaet_vollgitter/daten/methodenmatrix_voll.csv'
        )
        if legacy_csv.is_file() and not (stage / 'daten' / 'methodenmatrix_voll.csv').is_file():
            (stage / 'daten').mkdir(parents=True, exist_ok=True)
            shutil.copy2(legacy_csv, stage / 'daten' / 'methodenmatrix_voll.csv')
        for archive_name in archives:
            with field_loader.open_field_archive(archive_name, verify=False) as zf:
                for member in zf.namelist():
                    if member.startswith(prefix) and not member.endswith('/'):
                        dest = stage / member[len(prefix) :]
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(zf.read(member))
        prev_data = os.environ.get('KAV_DATA')
        prev_basis = os.environ.get('KAV_BASIS')
        os.environ['KAV_DATA'] = str(stage / 'daten')
        os.environ['KAV_BASIS'] = str(stage / 'basis')
        try:
            _run_checks()
        finally:
            if prev_data is None:
                os.environ.pop('KAV_DATA', None)
            else:
                os.environ['KAV_DATA'] = prev_data
            if prev_basis is None:
                os.environ.pop('KAV_BASIS', None)
            else:
                os.environ['KAV_BASIS'] = prev_basis


if __name__ == '__main__':
    main()
