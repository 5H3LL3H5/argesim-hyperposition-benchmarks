# ruff: noqa: E401, E402, E701, E702, F401
"""Create an implementation-to-evidence register at the exact tested source."""
from pathlib import Path as _ArgPath
import sys as _arg_sys
for _p in _ArgPath(__file__).resolve().parents:
    if (_p / 'argesim_benchmarks').is_dir():
        if str(_p) not in _arg_sys.path:
            _arg_sys.path.insert(0, str(_p))
        break
from pathlib import Path
import csv,json,hashlib,ast
from collections import defaultdict
base=Path(__file__).resolve().parents[1];src=base/'quellen/argesim_benchmarks/solvers';out=base/'messung'
with (out/'vertragsproben.csv').open() as io:records=list(csv.DictReader(io))
with (out/'extension.csv').open() as io:matrix=list(csv.DictReader(io))
families=[
 ('qss',[1,2,3,4],'6.3','Erster Banddurchgang an einem Meldepolynom vom Grad p\u22121','Explizite Taylorentwicklung f\u00fcr autonome glatte Abschnitte. Eine externe Ableitungs\u00e4nderung kann den Termin vorziehen.'),
 ('cqss',[1],'6.4A','Feste Zellmitte, Nachmeldung am Rand','Ohne Hysterese sind sofortige Wechsel an einem Zellrand m\u00f6glich.'),
 ('bqss',[1],'6.4B','Vorw\u00e4rtsrichtung zum ausgew\u00e4hlten Gitterwert und widersprechende Steigung','Halten nahe der Ruhelage ist algorithmisch m\u00f6glich. Das grobe Quantum liefert dann eine ungenaue Bahn.'),
 ('liqss',[1,2,3],'6.5A','Schwellenwahl bei lokaler Diagonallinearisierung','Die \u00fcbrigen Komponenten wirken als Eing\u00e4nge. Eine starke Kreuzkopplung kann kurze Intervalle erzwingen.'),
 ('mliqss',[1,2,3],'6.5B','Ausgel\u00f6ste gemeinsame L\u00f6sung f\u00fcr ein gekoppeltes Komponentenpaar','Mit und ohne Paaraktivierung getrennt pr\u00fcfen. Stufe 3 ist eine Implementierungserweiterung.'),
 ('eliqss',[1,2,3],'6.6','Vorgegebener Defekt \u00fcber das Quantenband','EQSS-Namen sind Aliasse. Ein R\u00fcckgriff auf den dokumentierten Kandidaten ist im Code m\u00f6glich.'),
 ('cheqss',[1,2,3],'6.6','Tschebyscheff-Form im Fehlerband','Erste Ordnung verwendet den gemeinsamen linearen Fall. Interne Extremstellen beachten.'),
 ('liqss-bdf',[0],'6.5C','LIQSS2- und BDF-Partition mit interpoliertem Austausch','Ergebnis h\u00e4ngt von BDF-Partition, Makroschritt und Kopplungstoleranz ab.')]
rows=[]
for name,orders,fig,mechanism,scope in families:
    for p in orders:
        m=name+(str(p) if p else '')
        module='qss.py' if m in ('qss1','qss2','cqss1') else 'backward_qss.py' if m=='bqss1' else 'mixed_qss.py' if m=='liqss-bdf' else 'advanced_qss.py'
        f=src/module;defs={n.name:n.lineno for n in ast.parse(f.read_text()).body if isinstance(n,ast.FunctionDef)}
        method=m.replace('-','_');unit=[r for r in records if r['method']==m];primary=[r for r in matrix if r['method']==m]
        rows.append([m,p or 'partitioniert',fig,module+':'+str(defs[method]),hashlib.sha256(f.read_bytes()).hexdigest(),mechanism,scope,len(unit),sum(r['ok']=='True' for r in unit),len(primary),sum(r['status']=='pass' for r in primary)])
for p in [1,2]:
    rows.append([f'qss{p}-log',p,'6.7A','qss.py / relative_quantum','','Schwelle bei jeder eigenen Meldung neu ansetzen','Relative Schwelle mit komponentenweiser Untergrenze. Unter den 520 Zeilen separat behandelt.','','','',''])
    rows.append([f'Gruppen-QSS{p}',p,'6.7B','kavitaet_vollgitter/src/gruppen_qss.cpp','','Minimum \u00fcber alle Zellschwellen','Eine schnelle Zelle l\u00f6st die Gruppenmeldung aus. Unabh\u00e4ngiger Codepfad, zwei frische Gittergegenproben je Ordnung.','','','',''])
with (out/'methodenregister.csv').open('w',newline='') as io:
    w=csv.writer(io);w.writerow(['Methode','Ordnung','Bild','Einstieg','SHA256 Modul','Entscheidung','Geltungsbereich','Analytische Proben','Davon bestanden','456er Eintr\u00e4ge','Davon bestanden']);w.writerows(rows)
assert len(rows)==23
