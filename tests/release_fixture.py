"""Tiny real-Git release fixture; does not import the gate or the producer."""
import hashlib
import io
import json
import os
import subprocess
import tempfile
import warnings
import zipfile
from pathlib import Path

CORE_NAMES = ('core_bachelor', 'cp2_feldlabor', 'cp2_genauigkeit', 'kavitaet_verlauf',
              'pdes_partitionierung', 'qss_pruefung', 'revisionspruefung')
ALL_NAMES = CORE_NAMES + ('bildpruefung', 'codano', 'cp2_operatoren', 'cp_dynamik',
                         'fno_benchmarks', 'fno_transfer', 'kavitaet_kleingitter',
                         'kavitaet_vollgitter', 'messplanung', 'modaloperator',
                         'operator_vergleich', 'physik_residual', 'transferatlas')
EXPERIMENTS = (
    'me01_euler_energy_growth', 'me02_rk_convergence_order', 'me03_stability_limits',
    'me04_stiffness', 'me05_newton_convergence', 'me06_dae_constraint_drift',
    'me07_qss_event_sequences', 'me08_quantization_accuracy', 'me09_scheduler_complexity',
    'me10_pdes_synchronization', 'me11_negative_speedups_false_sharing',
    'me12_pde_grid_convergence_mol', 'me13_lbm_d2q9_boundary_conditions',
    'me14_fourier_spectral_truncation', 'me15_elementary_neural_operator',
    'me16_pod_model_reduction', 'me17_kalman_estimation', 'me18_mpc_receding_horizon',
)
MINI_ROOT = 'labs/_mini_experiments/'
FIELD_ROOT = 'docs/lehrbuch/gesamtausgabe/pakete/'
FIELD_INDEX = FIELD_ROOT + 'Feldpakete.json'
BUILD_INFO = 'M14_BUILD.json'
PRODUCER = 'scripts/build_studienbuch.py'
F = 'Transfer_und_Vergleichsfelder.zip'
G = 'CP2_Operatorfelder.zip'


def encoded(data):
    return (json.dumps(data, sort_keys=True) + '\n').encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Fixture:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix='release-regression-')
        self.base = Path(self.temp.name)
        self.root = self.base / 'source'
        self.root.mkdir()
        self.archive = self.base / 'lab.zip'
        self.manifest = self.base / 'record.json'
        self.files = {}
        self.git('init', '-q')
        self.git('config', 'user.email', 'release-test@example.invalid')
        self.git('config', 'user.name', 'Offline regression fixture')
        self.put(PRODUCER, b'REVISION = "v12"\n')
        for lab in ALL_NAMES:
            for name in ('README.md', 'model.py', 'impl.py', 'evaluate.py', 'exercises.md',
                         'tests/test_lab.py', 'experiments/run_experiment.py',
                         'reference/reference_summary.json', 'results/data.csv', 'results/SHA256SUMS',
                         'figures/generate_figures.py'):
                self.put(f'labs/{lab}/{name}', (f'# fixture {lab}/{name}\n').encode())
            self.put(f'labs/{lab}/config/lab_config.json', encoded({
                'lab_id': lab, 'field_archives': [F] if lab == 'revisionspruefung'
                else [G] if lab == 'codano' else [],
            }))
        for mini in EXPERIMENTS:
            prefix = MINI_ROOT + mini + '/'
            data = {'run.py': b'print("fixture")\n', 'README.md': b'Fixture\n',
                    'contract.json': encoded({'mini_experiment_id': mini})}
            for name, value in data.items():
                self.put(prefix + name, value)
            self.put(prefix + 'SHA256SUMS', ''.join(f'{digest(d)}  {p}\n' for p, d in sorted(data.items())).encode())
        for name in ('field_loader.py', 'lab_runtime.py'):
            self.put('labs/_shared/' + name, b'# shared fixture\n')
        for pkg in ('argesim_benchmarks', 'nsa_devs'):
            self.put(pkg + '/__init__.py', b'# runtime fixture\n')
        self.put('tests/test_qss_calendar_regressions.py', b'# regression fixture\n')
        core = 'labs/core_bachelor/'
        self.put(core + 'experiments/pruefen.py', b'print("root runner")\n')
        self.put(core + 'reference/c21-idas.json', b'{}\n')
        self.put(core + 'impl.cpp', b'// fixture\n')
        self.put(core + 'results/qss-extension.csv', b'x,y\n0,1\n')
        for name in ('auditproben', 'grundlagen', 'kapitelproben', 'kapitelvergleich', 'methodenlabor', 'rk4_vertrag'):
            self.put(core + f'experiments/{name}.py', f'# {name}\n'.encode())
        self.put(core + 'experiments/kapitelvergleich.py', b'HERE.parent / "results/qss-extension.csv"\n')
        self.put(core + 'experiments/auditproben.py',
                 b'Path(__file__).resolve().parents[2] / "cp2_feldlabor/results/rope/rope-metrics.json"\n')
        self.put(core + 'experiments/beispiele/benchmarkbilanz.py',
                 b'Path(__file__).resolve().parents[2] / "results/qss-extension.csv"\n')
        self.put('labs/revisionspruefung/experiments/taktkalender.py', b'# calendar\n')
        self.put('docs/lehrbuch/studienbuch/material/START_HIER.txt', b'fixture start\n')
        self.put('book/figures/band1/fixture.svg', b'<svg/>\n')
        self.put('docs/lehrbuch/gesamtausgabe/kapitel/16.md', b'# Chapter 16\n')
        self.put('docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md', b'# Fixture\n')
        self.fields, self.expanded = {}, {}
        for name, label, count in ((F, 'f', 8), (G, 'g', 2)):
            member = f'rechenlabor/field_{label}/data.csv'
            self.expanded[member] = b'0,1\n'
            payload = io.BytesIO()
            with zipfile.ZipFile(payload, 'w') as archive:
                archive.writestr(member, self.expanded[member])
            self.set_field(name, payload.getvalue(), count)
        self.commit()

    def close(self):
        self.temp.cleanup()

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_AUTHOR_DATE='2026-01-01T00:00:00Z', GIT_COMMITTER_DATE='2026-01-01T00:00:00Z')
        return subprocess.check_output(['git', '-C', str(self.root), *args], env=env,
                                       stderr=subprocess.PIPE, text=True).strip()

    def commit(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'fixture revision')
        self.head = self.git('rev-parse', 'HEAD')
        return self.head

    def put(self, path, data):
        self.files[path] = data
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def set_field(self, name, data, count):
        part_names = [f'{name}.{i + 1:03}' for i in range(count)]
        for i, part in enumerate(part_names):
            self.put(FIELD_ROOT + part, data[i * len(data) // count:(i + 1) * len(data) // count])
        self.fields[name] = {'parts': part_names, 'size': len(data), 'sha256': digest(data)}
        self.put(FIELD_INDEX, encoded(self.fields))

    def members(self, variant='core', core_all=False):
        selected = ALL_NAMES if variant == 'full' or core_all else CORE_NAMES
        prefixes = tuple(f'labs/{lab}/' for lab in selected) + (
            MINI_ROOT, 'labs/_shared/', 'argesim_benchmarks/', 'nsa_devs/')
        entries = {p: d for p, d in self.files.items() if p.startswith(prefixes)}
        # Independent handwritten fixture layout, not producer/gate inventory.
        core = 'labs/core_bachelor/'
        aliases = {
            'pruefen.py': core + 'experiments/pruefen.py',
            'rechenlabor/c21-idas.json': core + 'reference/c21-idas.json',
            'rechenlabor/rhs_vertrag.cpp': core + 'impl.cpp',
            'daten/qss-extension.csv': core + 'results/qss-extension.csv',
            'rechenlabor/qss-extension.csv': core + 'results/qss-extension.csv',
            'rechenlabor/revisionspruefung/taktkalender.py': 'labs/revisionspruefung/experiments/taktkalender.py',
        }
        for name in ('auditproben', 'grundlagen', 'kapitelproben', 'kapitelvergleich', 'methodenlabor', 'rk4_vertrag'):
            aliases[f'rechenlabor/{name}.py'] = core + f'experiments/{name}.py'
        for dest, src in aliases.items():
            entries[dest] = self.files[src]
        entries['rechenlabor/kapitelvergleich.py'] = b'HERE / "qss-extension.csv"\n'
        entries['rechenlabor/auditproben.py'] = b'ROOT / "rechenlabor/cp2_feldlabor/rope/rope-metrics.json"\n'
        entries['beispiele/benchmarkbilanz.py'] = b'ROOT / "daten/qss-extension.csv"\n'
        for prefix in ('rechenlabor/qss_pruefung/quellen/', 'rechenlabor/messplanung/projekt/',
                       'rechenlabor/kavitaet_vollgitter/basis/original/', 'rechenlabor/kavitaet_kleingitter/original/'):
            for pkg in ('argesim_benchmarks', 'nsa_devs'):
                entries[prefix + pkg + '/__init__.py'] = self.files[pkg + '/__init__.py']
        entries['rechenlabor/qss_pruefung/programme/test_qss_calendar_regressions.py'] = self.files['tests/test_qss_calendar_regressions.py']
        for rel in ('kapitel/16.md', 'lehrbuch_numerische_simulation.md'):
            entries[rel] = self.files['docs/lehrbuch/gesamtausgabe/' + rel]
        if variant != 'full':
            entries['START_HIER.txt'] = self.files['docs/lehrbuch/studienbuch/material/START_HIER.txt']
            entries['book/figures/band1/fixture.svg'] = self.files['book/figures/band1/fixture.svg']
        alias_labs = selected if variant == 'full' else ('cp2_feldlabor', 'cp2_genauigkeit')
        for lab in alias_labs:
            if lab != 'core_bachelor':
                entries[f'rechenlabor/{lab}/data.csv'] = self.files[f'labs/{lab}/results/data.csv']
        fields = self.fields if variant == 'full' or core_all else {F: self.fields[F]}
        entries[FIELD_INDEX] = encoded(fields)
        for record in fields.values():
            for part in record['parts']:
                entries[FIELD_ROOT + part] = self.files[FIELD_ROOT + part]
        if variant == 'full':
            entries.update(self.expanded)
        entries[BUILD_INFO] = encoded({'schema_version': 1, 'commit': self.head,
                                      'variant': variant, 'core_all': core_all, 'edition': 'v12'})
        return entries

    def publish(self, entries, *, duplicate=None, edition='v12', info_override=None):
        with zipfile.ZipFile(self.archive, 'w') as archive:
            for path, data in entries.items():
                archive.writestr(info_override if info_override and info_override.filename == path else path, data)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', UserWarning)
                    archive.writestr(duplicate, entries[duplicate])
        self.rehash(edition=edition)

    def rehash(self, *, edition='v12'):
        self.manifest.write_bytes(encoded({'edition': edition,
                                          'outputs_sha256': {self.archive.name: digest(self.archive.read_bytes())}}))
