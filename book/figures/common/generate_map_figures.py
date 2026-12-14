"""Generate all 9 cross-volume visual learning maps (fig_LB_01_map..fig_LB_09_map).

Each map presents a consistent three-volume visual identity using the
Okabe-Ito colorblind-safe palette from ``book/figures/style.py``:
- Band I (blue): Physics, modeling assumptions, conservation laws, math model, analysis (Stages 1-6)
- Band II (orange): Numerical methods, solver algorithms, software contracts, verification (Stages 7-10)
- Band III (green): Experiments, benchmark comparisons, interpretation, application (Stages 11-14)

The script also writes:
- ``docs/quality/didactic_excellence/figure_audit/learning_maps_registry.json`` (12-field schema)
- ``book/figures/figure_registry_band0_maps.csv``
- ``docs/quality/grand_revision/traceability/manifests/m9_fig_maps.json``
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("SOURCE_DATE_EPOCH", "1795651200")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from book.figures.style import PALETTE, apply_book_style, save_figure  # noqa: E402
from tools.review_workflows import common  # noqa: E402

COMMON_DIR = Path(__file__).resolve().parent
FIGURES_DIR = COMMON_DIR.parent
LEITBEISPIEL_DIR = REPO_ROOT / "docs" / "quality" / "didactic_excellence" / "leitbeispiele"
LEARNING_MAPS_REGISTRY_PATH = (
    REPO_ROOT
    / "docs"
    / "quality"
    / "didactic_excellence"
    / "figure_audit"
    / "learning_maps_registry.json"
)
BAND0_CSV_PATH = FIGURES_DIR / "figure_registry_band0_maps.csv"
MANIFEST_PATH = (
    REPO_ROOT
    / "docs"
    / "quality"
    / "grand_revision"
    / "traceability"
    / "manifests"
    / "m9_fig_maps.json"
)
GENERATOR_REL = "book/figures/common/generate_map_figures.py"
VERIFIED_UTC = "2026-12-04T23:15:00Z"
SEED = 42

MEDIABOX_RE = re.compile(
    rb"/MediaBox\s*\[\s*([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s*\]"
)


@dataclass(frozen=True)
class MapSpec:
    example_id: str
    figure_id: str
    traceability_id: str
    title_de: str
    subtitle_de: str
    related_equation: str
    band1_anchors: str
    band1_cards: tuple[tuple[str, str], tuple[str, str], tuple[str, str]]
    band2_anchors: str
    band2_cards: tuple[tuple[str, str], tuple[str, str], tuple[str, str]]
    band3_anchors: str
    band3_cards: tuple[tuple[str, str], tuple[str, str], tuple[str, str]]
    transition_12: str
    transition_23: str
    variants_note: str
    description_ascii: str
    input_data_paths: str
    solver_id: str


STAGES_14: tuple[tuple[int, str, str], ...] = (
    (1, "Ph\u00e4n.", "band1"),
    (2, "Skizze", "band1"),
    (3, "Annahm.", "band1"),
    (4, "Gesetze", "band1"),
    (5, "Modell", "band1"),
    (6, "Analys.", "band1"),
    (7, "Methode", "band2"),
    (8, "Algor.", "band2"),
    (9, "Code", "band2"),
    (10, "Verif.", "band2"),
    (11, "Exp.", "band3"),
    (12, "Vergl.", "band3"),
    (13, "Deut.", "band3"),
    (14, "Praxis", "band3"),
)


MAP_SPECS: tuple[MapSpec, ...] = (
    MapSpec(
        example_id="LB-01",
        figure_id="fig_LB_01_map",
        traceability_id="m9:fig:LB_01_map",
        title_de="LB-01: Feder-Masse-D\u00e4mpfer (Lineare Schwingung & Energie)",
        subtitle_de="Mechanischer Oszillator | CP1-A / CP2-1 | Zustandsvektor $y = (q, v)^T$",
        related_equation="eq:I_2_oscillator_ode",
        band1_anchors="Kap. I.2, I.4, I.5, I.6 (Folgefaden)",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Federwagen; +4 % Euler-Energie im Labor/I.5; Freischnitt (q, v)."),
            ("3-4 Annahmen & Gesetze", "Punktmasse m, Hooke (-k*q), D\u00e4mpfer (-c*v); Impuls- & Energiebilanz."),
            ("5-6 Modell & Analysis", "m*q''+c*q'+k*q=F(t); Eigenwerte, zeta, Phase & Exaktl\u00f6sung."),
        ),
        band2_anchors="Kap. II.1, II.2, II.7",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "Euler, Heun, RK4, DP5(4) FSAL/PI-Regler, Hermite, QSS1-4."),
            ("9 Software & Vertr\u00e4ge", "Zustandslose RHS in explicit.py, embedded23.py, qss.py, rhs_vertrag.cpp."),
            ("10 Verifikation", "E_ges = E_kin+E_pot+E_diss = const; Konvergenz p=1,2,4,5; Exakt-Orakel."),
        ),
        band3_anchors="Kap. III.1, III.2, III.7, III.9, III.10, III.12",
        band3_cards=(
            ("11 Experimente & Labore", "labs/core_bachelor, labs/cp_dynamik (CP1-A/CP2-1), labs/qss_pruefung."),
            ("12-13 Vergleich & Deutung", "RMSE/sigma_y, Dolan-Mor\u00e9; Trennung Modell-, Schritt- & RHS-Fehler."),
            ("14 Anwendung", "Kalman-Sch\u00e4tzung unter Rauschen, UQ & Methodenwahl-Synthese."),
        ),
        transition_12="ODE",
        transition_23="Daten",
        variants_note=(
            "Varianten: I.5/Labor unged\u00e4mpft (m=1, k=4 bzw. m=2, k=8, c=0); I.2 nominal (m=2, c=1,5, k=8); "
            "CP1-A/CP2-1 Monte-Carlo (m=450, k=9000, d in [800,1200]; je Lauf konstantes d)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-01 Feder-Masse-Daempfer",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-01.json",
        solver_id="explicit+embedded23+cp1_parallel+cp2_parallel",
    ),
    MapSpec(
        example_id="LB-02",
        figure_id="fig_LB_02_map",
        traceability_id="m9:fig:LB_02_map",
        title_de="LB-02: Elektrischer Schwingkreis (RC / RLC / Shockley-Diode C21)",
        subtitle_de="Schaltkreise & Index-1-DAEs | ARGESIM C21 (C03) | Faltstelle z_* = 0,306 V",
        related_equation="eq:I_8_rc_dae",
        band1_anchors="Kap. I.2, I.7, I.8, I.9",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "RC-Sprung, RLC-Schwingf\u00e4lle, Diode (Verbraucherz\u00e4hlpfeile)."),
            ("3-4 Annahmen & Gesetze", "Konzentrierte R, L, C; C*u'=i, Kirchhoff-Masche, Shockley-Kennlinie."),
            ("5-6 Modell & Analysis", "Singul\u00e4re M=diag(C,0) (Index 1), Stromsprung, Faltpunkt b_turn."),
        ),
        band2_anchors="Kap. II.3, II.4, II.5, II.7, II.8",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "ESDIRK32, Radau IIA, BDF/IDAS, ged\u00e4mpftes Newton, LIQSS/mLIQSS."),
            ("9 Software & Vertr\u00e4ge", "c21_state_events.py (locking/shortcut/explicit), dae.py, mixed_qss.py."),
            ("10 Verifikation", "Konsistente Initialisierung (IDACalcIC), ||F||<=1e-12, Astwahl."),
        ),
        band3_anchors="Kap. III.2, III.3, III.12, Anh. B.13",
        band3_cards=(
            ("11 Experimente & Labore", "CLI C21 rlc-diode: 149 Wechsel in 500 \u00b5s (Shockley-DAE). qss_pruefung."),
            ("12-13 Vergleich & Deutung", "Falte bei b = 0,280 V: Aufl\u00f6sung nach z singul\u00e4r. Astwahl pr\u00fcfen."),
            ("14 Anwendung", "Leistungselektronik (C03 Klasse-E, $10^8$ R-Kontrast) & Schaltnetze."),
        ),
        transition_12="DAE",
        transition_23="Takt",
        variants_note=(
            "Varianten: I.2/I.8 RC-DAE (R=1/3 kOhm, C=1/2 mF); I.2 RLC (L=0,1 H, R=12/63,2/150 Ohm); "
            "C21 Diode (Shortcut 2D-ODE vs Explizit 3D-DAE); verwandt: C03 (T=10 us)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-02 Elektrischer Schwingkreis",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-02.json",
        solver_id="c21_state_events+dae+embedded23+mixed_qss",
    ),
    MapSpec(
        example_id="LB-03",
        figure_id="fig_LB_03_map",
        traceability_id="m9:fig:LB_03_map",
        title_de="LB-03: Chemische Reaktionssysteme (Lithium-Cluster C01)",
        subtitle_de="Steife Mehrskalen-Kinetik | ARGESIM C01 | Zustand (r, m, f)",
        related_equation="eq:III_2_c01",
        band1_anchors="Kap. I.1, I.2, I.7",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Einzelne F-Zentren f, Zweieraggregate m und Dreieraggregate r in LiF."),
            ("3-4 Annahmen & Gesetze", "Defektkinetik in Lithiumfluorid; Bilanz der Defekt\u00e4quivalente."),
            ("5-6 Modell & Analysis", "Isomer-Entkopplung (s,d) & C01-ODE; 3r+2m+f, Gleichgewicht f*=P/L."),
        ),
        band2_anchors="Kap. II.3, II.8",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "Explizite Stabilit\u00e4tsgrenze vs ESDIRK32, Radau IIA, BDF, LIQSS-BDF."),
            ("9 Software & Vertr\u00e4ge", "c01_lithium_cluster.py (c01_rhs, c01_steady_state, solve_c01)."),
            ("10 Verifikation", "Positivit\u00e4t r,m,f>=0, Defektbilanz & Task-C-Gleichgewicht."),
        ),
        band3_anchors="Kap. III.1, III.2, III.9, III.12, Anh. B.2",
        band3_cards=(
            ("11 Experimente & Labore", "CLI run C01 A/B/C (L_loss = $10^2$..$10^4$), labs/core_bachelor."),
            ("12-13 Vergleich & Deutung", "RK45-Schrittexplosion vs implizite L\u00f6ser; schnelle Mode begrenzt h."),
            ("14 Anwendung", "Steife Reaktionskinetik, Pharmakokinetik (C15) & Identifikation."),
        ),
        transition_12="Steif",
        transition_23="Skala",
        variants_note=(
            "Varianten: I.2 Didaktisches 2-Spezies-Isomer-Modell (a,b -> s,d, k=499,5, gamma=1) vs "
            "C01 Defektzentren in LiF (k_r=1, k_f=0,1, L_loss in [$10^2$, $10^4$], P=0 bzw. $10^4$)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-03 Chemische Reaktionssysteme C01",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-03.json",
        solver_id="c01_lithium_cluster+embedded23+mixed_qss",
    ),
    MapSpec(
        example_id="LB-04",
        figure_id="fig_LB_04_map",
        traceability_id="m9:fig:LB_04_map",
        title_de="LB-04: Mechanisches und Stiftpendel (C07, C21-Rotationspendel)",
        subtitle_de="Nichtlineare Mechanik, Index-3-DAE & hybrider Stiftsto\u00df | l=1,0 m -> l_s=0,3 m",
        related_equation="eq:I_8_pendulum",
        band1_anchors="Vorwort, Kap. I.1, I.2, I.4, I.8, I.9",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "1m-Pendel (5 vs 60 deg, +6,8 %); DAE-Drift; Stift bei phi_p=-pi/12."),
            ("3-4 Annahmen & Gesetze", "Punktmasse, starres Seil; Drehimpuls, Zwang g=0, v=L*omega stetig."),
            ("5-6 Modell & Analysis", "Elliptisches Integral K(mu); Index-3-DAE; Sprung $\\omega^+=(10/3)\\omega^-$."),
        ),
        band2_anchors="Kap. II.4, II.5",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "Symplektisches RATTLE, Baumgarte, Brent-ULP & HybridMode-Reset."),
            ("9 Software & Vertr\u00e4ge", "c07_constrained_pendulum.py, dae.py (RATTLE), roots.py, hybrid.py."),
            ("10 Verifikation", "Radialdefekt in m; quadratischer Defekt in m\u00b2; Kontaktzeit separat."),
        ),
        band3_anchors="Kap. III.2, III.9, III.12, Anh. B.5",
        band3_cards=(
            ("11 Experimente & Labore", "CLI run C07 A/B/C, C21 pendulum-basic, 456-Matrix (26/57)."),
            ("12-13 Vergleich & Deutung", "CQSS1/RK45 vs ungesch\u00fctztes QSS3/4; RATTLE vs Euler; Energieprobe."),
            ("14 Anwendung", "Mehrk\u00f6rperrobotik (SCARA C11), Seilkran (C13) & Strukturwechsel."),
        ),
        transition_12="Zwang",
        transition_23="Reset",
        variants_note=(
            "Varianten: Vorwort/I.1/I.8 unged\u00e4mpft (d=0, m=1, l=1); C07 ged\u00e4mpft (m=1,02, d=0,2/0,1, phi_p=-pi/12 "
            "bzw. -pi/24; III.2 zeigt d=0 f\u00fcr Sprunginvarianz); C21 Rotationspendel (2D <-> 4D)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-04 Mechanisches und Stiftpendel",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-04.json",
        solver_id="c07_constrained_pendulum+dae+roots+hybrid",
    ),
    MapSpec(
        example_id="LB-05",
        figure_id="fig_LB_05_map",
        traceability_id="m9:fig:LB_05_map",
        title_de="LB-05: Kran mit pendelnder Last (ARGESIM C13 & Offset-free MPC)",
        subtitle_de="Flaggschiff-Faden | m_c=10 kg, m_l=100 kg, r=5,0 m, tau_a=0,25 s, dt=0,1 s",
        related_equation="eq:III_11_c13_cont",
        band1_anchors="Kap. I.1, I.2, I.4, I.8, I.9",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Laufkatze mit Last unter Windpuls (-800 N); Freischnitt (x_c, alpha)."),
            ("3-4 Annahmen & Gesetze", "Seil r=5,0 m, T & V nach Lagrange, Seilzwang (DAE), tau_a=0,25 s."),
            ("5-6 Modell & Analysis", "4D/5D-ODE & Seil-DAE; Linearisierung, Eigenfreq. 4,646 rad/s."),
        ),
        band2_anchors="Kap. II.1, II.4, II.5, II.7",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "RK4/RK45/DOP853, Radau/BDF, QSS-Analyse (0/24), ZOH & Bremse."),
            ("9 Software & Vertr\u00e4ge", "c13_crane.py (c13_nonlinear_rhs, C13Controller), DAE & Takt-dt=0,1 s."),
            ("10 Verifikation", "Impuls -2400 N*s, |g|<=1e-12, 456-Matrix (2/57 vs QSS-Ausfall)."),
        ),
        band3_anchors="Kap. III.10, III.11, III.12, Anh. B.9",
        band3_cards=(
            ("11 Experimente & Labore", "C13 Tasks A/B/C & m4_mpc_crane_study (LQR, Standard/Offset-free MPC)."),
            ("12-13 Vergleich & Deutung", "Offset 0,495 m -> 0,002 m; Residuen-W\u00e4chter rettet 3x-Mismatch (0,210 rad)."),
            ("14 Anwendung", "PBH-Beobachtbarkeit, Kalman, FISTA/Dykstra-QP & Surrogat-Fallback."),
        ),
        transition_12="5D-DAE",
        transition_23="ZOH",
        variants_note=(
            "Varianten: 4D-Lagrange/Index-3-DAE (Band I) -> 5D-c13_crane.py mit Antrieb f_c'=-4(f_c-u) "
            "(r=5,0 m, BrakeTimeout=3 s, MaxPos=5 m) -> 6D-St\u00f6rbeobachter + 3x-Surrogat-Proxy (Band III)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-05 Kran mit pendelnder Last C13",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-05.json",
        solver_id="c13_crane+crane_c13+mpc+estimators",
    ),
    MapSpec(
        example_id="LB-06",
        figure_id="fig_LB_06_map",
        traceability_id="m9:fig:LB_06_map",
        title_de="LB-06: Sto\u00df- und Kontaktprobleme (C12 Kugelreihe, C21 H\u00fcpfball)",
        subtitle_de="Ereignisketten, Saltation & Zeno-Akkumulation | C12 (e in [0,1]) & C21 (T_* = 27,129 s)",
        related_equation="eq:I_9_saltation",
        band1_anchors="Kap. I.3, I.9",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Impulskette in 4 Kugeln (C12) & Zeno-Akkumulation bis T_* (C21)."),
            ("3-4 Annahmen & Gesetze", "Paarsto\u00df (e) vs Kelvin-Voigt-Kontakt (k=1e6, d=500); Impulssatz."),
            ("5-6 Modell & Analysis", "Hybrider Automat, T_*=19*t_1, Saltationsmatrix S & Zeitfehlerschranke."),
        ),
        band2_anchors="Kap. II.5, II.6, II.9",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "EventBracket (ULP), Grazing-Splitting & O(1)-Nachbar-Rescheduling."),
            ("9 Software & Vertr\u00e4ge", "c12_collision_processes.py, c21_state_events.py, roots.py, calendars.py."),
            ("10 Verifikation", "C12 e=1 -> (0,0,0,1) bei t=1,2,3 s; C21 100 St\u00f6\u00dfe; Rest-Mode."),
        ),
        band3_anchors="Kap. III.2, III.3, III.12, Anh. B.8/B.13",
        band3_cards=(
            ("11 Experimente & Labore", "C12 Sweep e in [0,18;1], 10000 MC; C21 event/dynamic, qss_pruefung."),
            ("12-13 Vergleich & Deutung", "QSS2 (36) vs RK45 (148) auf C12; ungesch\u00fctztes QSS3/4 verfehlt t_2."),
            ("14 Anwendung", "Granulare Sto\u00dfkaskaden, Ereigniskalender & Kontaktmechanik."),
        ),
        transition_12="Guard",
        transition_23="Events",
        variants_note=(
            "Varianten: C12 Relativabstand y_i=a=1,0 m (Code nutzt d=1,0 m vs Skizze r=0,05 m; skaleninvariant); "
            "C21 H\u00fcpfball Event-Contact (mu=0,9, beta=0/0,002) vs Dynamic-Contact (k=1e6, d=500, w)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-06 Stoss- und Kontaktprobleme",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-06.json",
        solver_id="c12_collision+c21_state_events+roots+calendars",
    ),
    MapSpec(
        example_id="LB-07",
        figure_id="fig_LB_07_map",
        traceability_id="m9:fig:LB_07_map",
        title_de="LB-07: W\u00e4rmeleitung und Diffusion (Heizstab & Grundwasser C19R)",
        subtitle_de="Kontinuumsphysik, MOL, TVD & SciML | C19R (71x41 / 65x33) & 2-Feld-Diffusion",
        related_equation="eq:III_4_c19r_pde",
        band1_anchors="Kap. I.1, I.2, I.3, I.10",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Abk\u00fchlsensor, Metallstab & 2D-Grundwasserfahne mit Brunnen (5,0) m."),
            ("3-4 Annahmen & Gesetze", "Fourier- & Fick-Gesetz, Advektion-Dispersion, FVM-Flussbilanz."),
            ("5-6 Modell & Analysis", "1D-MOL (~$N^2$), Green-Kern (45021,6 mg/$\\mathrm{m}^3$), Pe_h<=2; Punkt- und Zellmessung."),
        ),
        band2_anchors="Kap. II.3, II.10, II.11",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "FVM + Minmod/MC-TVD, SSP-CFL, gef\u00e4rbte Sparse-Jacobi & PDES."),
            ("9 Software & Vertr\u00e4ge", "c19_groundwater.py, pde.py, sciml/operators.py, control/rom.py."),
            ("10 Verifikation", "Masse 1728000 mg, Feldabstand zu RK4, Vorzeichen beachten, Fixed-Centers 0,93 %."),
        ),
        band3_anchors="Kap. III.1, III.4, III.8, III.9, III.10, III.12",
        band3_cards=(
            ("11 Experimente & Labore", "C19R A/B/C, labs/messplanung (5101 Raten DP), labs/operator_vergleich."),
            ("12-13 Vergleich & Deutung", "Fixed-Centers vs Fixed-Faces; Zellmittel 44104 vs 45021; NO-OOD."),
            ("14 Anwendung", "Grundwassersanierung (Wochenplan), optimale Sensorik & POD-ROM."),
        ),
        transition_12="MOL",
        transition_23="Felder",
        variants_note=(
            "Varianten: I.2/I.10 1D-Heizstab (C_th=120 J/K); C19R Code isotrop (alpha=0,05 m, 71x41, dx=1 m) vs "
            "III.4 Konvergenz (65x33, dx=0,25 m) & anisotrope PDE (D_x != D_y) + 2-Feld-Diffusion (III.8)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-07 Waermeleitung und Diffusion C19R",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-07.json",
        solver_id="c19_groundwater+pde+operators+rom",
    ),
    MapSpec(
        example_id="LB-08",
        figure_id="fig_LB_08_map",
        traceability_id="m9:fig:LB_08_map",
        title_de="LB-08: Kavit\u00e4tsstr\u00f6mung (ARGESIM CP2 Lid-Driven Cavity)",
        subtitle_de="D2Q9-LBM vs Vorticity-MOL & HPC | Re=1000 | 257x257 (66049 Knoten) & Hermite-Hankel",
        related_equation="eq:III_5_lbm_bgk",
        band1_anchors="Kap. I.1, I.10",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Wirbelbildung in $[0,1]^2$ bei Deckelzug U0=0,1; D/W/F & D2Q9-Stern."),
            ("3-4 Annahmen & Gesetze", "Schwach kompressibles BGK (Ma=0,173) vs inkompressible Navier-Stokes."),
            ("5-6 Modell & Analysis", "D2Q9-BGK + tau(Re), Vorticity-MOL, Hermite-Blend w(0)=w'(0)=0."),
        ),
        band2_anchors="Kap. II.7, II.10, II.11, II.12",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "D2Q9, Gruppen-QSS1-4, DOP853, POD-24, AoS->SoA & OpenMP/MPI."),
            ("9 Software & Vertr\u00e4ge", "D2Q9- und Gruppen-QSS-Kerne."),
            ("10 Verifikation", "Ghia (0,00961 bei $257^2$), Masse exakt (BB), QSS4 vs DOP853 0,000391 %."),
        ),
        band3_anchors="Kap. III.5, III.6, III.8, III.9, III.10, III.12",
        band3_cards=(
            ("11 Experimente & Labore", "CP2-Feldlabore und Operatorversuche."),
            ("12-13 Vergleich & Deutung", "15,77 % Modellabstand, Ursachen offen; 0,000391 % Zeitfehler; Rank-24 vs Hankel (<1 %)."),
            ("14 Anwendung", "HPC-CFD, Multi-Fidelity-Grob-Fein-Kopplung (5x) & ML-Surrogate."),
        ),
        transition_12="Gitter",
        transition_23="HPC",
        variants_note=(
            "Varianten: Gleichgewichtswand, Bounce-Back, Vorticity-MoL, Hermite-Hankel und CP2-Saite."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-08 Kavitaetsstroemung CP2",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-08.json",
        solver_id="cp2_parallel_and_distributed+cavity_d2q9+advanced_qss",
    ),
    MapSpec(
        example_id="LB-09",
        figure_id="fig_LB_09_map",
        traceability_id="m9:fig:LB_09_map",
        title_de="LB-09: ARGESIM-Benchmarkfamilie (C01-C22, CP1-CP2 Gesamt\u00fcbersicht)",
        subtitle_de="24 Benchmarks: 15 validated, 8 implemented, 1 specified | Score S<=1 & Evidenzgatter",
        related_equation="eq:III_12_score",
        band1_anchors="Kap. I.1, I.2, I.10, Anh.\u00a0A",
        band1_cards=(
            ("1-2 Ph\u00e4nomen & Skizze", "Alle 24 Probleme (ODE, DAE, Hybrid, PDE, DES, Stochastik, SciML)."),
            ("3-4 Annahmen & Gesetze", "Verifikation vs Validierung, Erhaltungs- & Ressourcenbilanzen."),
            ("5-6 Modell & Analysis", "4 RHS-Vertr\u00e4ge, HyperTime, Rangfolge-Umkehrsatz (Satz III.12.1)."),
        ),
        band2_anchors="Kap. II.1, II.6, II.9, II.12",
        band2_cards=(
            ("7-8 Methode & Algorithmus", "Unified solve_ivp / DesScheduler, 7-Schritte-Protokoll."),
            ("9 Software & Vertr\u00e4ge", "catalog.py, cli.py, runtime.py, nsa_devs/*, Gates 1-5."),
            ("10 Verifikation", "Normierter Score S <= 1, Ereignisfolge & SHA-256-Provenienz."),
        ),
        band3_anchors="Kap. III.1-III.7, III.11, III.12, Anh. B.2 (A.1-A.24)",
        band3_cards=(
            ("11 Experimente & Labore", "399/456/520/138-Studien, Transferatlas (5101 Raten), M4 SciML/MPC."),
            ("12-13 Vergleich & Deutung", "Dolan-Mor\u00e9, LOMO (RK45 7/8 au\u00dfer C05), Datenl\u00fccke C18."),
            ("14 Anwendung", "Reproduzierbare Methodenwahl-Landkarte f\u00fcr Forschung & Praxis."),
        ),
        transition_12="API",
        transition_23="Gates",
        variants_note=(
            "24er-Familie: 8 Hybrid/ODE in 456-Matrix (C03,C05,C07,C09,C11,C12,C13,C21) | 9 DES/Diskret "
            "(C02,C04,C06,C08,C10,C14,C16,C20,C22) | 7 PDE/Parallel/Ident (C01,C15,C17R,C18,C19R,CP1,CP2)."
        ),
        description_ascii="Cross-volume 14-stage learning map for LB-09 ARGESIM-Benchmarkfamilie",
        input_data_paths="docs/quality/didactic_excellence/leitbeispiele/LB-09.json",
        solver_id="catalog+cli+runtime+nsa_devs",
    ),
)


def _git_commit() -> str:
    proc = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _pdf_mediabox_pt(pdf_path: Path) -> tuple[float, float]:
    raw = pdf_path.read_bytes()
    match = MEDIABOX_RE.search(raw)
    if not match:
        return (0.0, 0.0)
    x0, y0, x1, y1 = (float(v) for v in match.groups())
    return (round(abs(x1 - x0), 2), round(abs(y1 - y0), 2))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _draw_box(
    ax: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    facecolor: str,
    edgecolor: str,
    lw: float = 1.0,
    rounding: float = 0.010,
    zorder: int = 2,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={rounding}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        transform=ax.transAxes,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def render_learning_map(spec: MapSpec) -> dict[str, Any]:
    width_in, height_in = apply_book_style(width_frac=1.0, aspect=1.02)
    fig = plt.figure(figsize=(width_in, height_in))
    ax = fig.add_axes([0.004, 0.004, 0.992, 0.992])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 1. Top header bar
    _draw_box(
        ax,
        0.008,
        0.908,
        0.984,
        0.084,
        facecolor=PALETTE["navy"],
        edgecolor=PALETTE["navy"],
        lw=1.0,
        rounding=0.010,
        zorder=2,
    )
    ax.text(
        0.020,
        0.964,
        spec.title_de,
        transform=ax.transAxes,
        fontsize=10.5,
        fontweight="bold",
        color="white",
        ha="left",
        va="center",
        zorder=3,
    )
    ax.text(
        0.020,
        0.928,
        spec.subtitle_de,
        transform=ax.transAxes,
        fontsize=8.2,
        color="#DCE7EE",
        ha="left",
        va="center",
        zorder=3,
    )

    # 2. Three volume columns (Band I, Band II, Band III)
    columns = (
        {
            "x": 0.008,
            "w": 0.288,
            "header": "Band I: Physik & Mathe",
            "sub": "Stufen 1-6 | Modell & Analysis",
            "color": PALETTE["blue"],
            "text_color": "#005587",
            "tint": "#F2F8FC",
            "card_bg": "#FFFFFF",
            "anchors": spec.band1_anchors,
            "cards": spec.band1_cards,
        },
        {
            "x": 0.356,
            "w": 0.288,
            "header": "Band II: Algorithmen & Code",
            "sub": "Stufen 7-10 | Solver & Tests",
            "color": PALETTE["orange"],
            "text_color": "#9A3412",
            "tint": "#FEF6F0",
            "card_bg": "#FFFFFF",
            "anchors": spec.band2_anchors,
            "cards": spec.band2_cards,
        },
        {
            "x": 0.704,
            "w": 0.288,
            "header": "Band III: Studien & Praxis",
            "sub": "Stufen 11-14 | Vergleich & Ziel",
            "color": PALETTE["green"],
            "text_color": "#065F46",
            "tint": "#EFF9F5",
            "card_bg": "#FFFFFF",
            "anchors": spec.band3_anchors,
            "cards": spec.band3_cards,
        },
    )

    col_top = 0.896
    col_bottom = 0.258
    col_h = col_top - col_bottom

    for col in columns:
        x0 = col["x"]
        w = col["w"]
        c = col["color"]
        _draw_box(
            ax,
            x0,
            col_bottom,
            w,
            col_h,
            facecolor=col["tint"],
            edgecolor=c,
            lw=1.3,
            rounding=0.012,
            zorder=2,
        )
        _draw_box(
            ax,
            x0,
            col_top - 0.074,
            w,
            0.074,
            facecolor=c,
            edgecolor=c,
            lw=1.0,
            rounding=0.010,
            zorder=3,
        )
        ax.text(
            x0 + w / 2.0,
            col_top - 0.024,
            col["header"],
            transform=ax.transAxes,
            fontsize=8.1,
            fontweight="bold",
            color="white",
            ha="center",
            va="center",
            zorder=4,
        )
        ax.text(
            x0 + w / 2.0,
            col_top - 0.054,
            col["sub"],
            transform=ax.transAxes,
            fontsize=7.1,
            color="#F5F8FA",
            ha="center",
            va="center",
            zorder=4,
        )

        # Anchor pill (2-line wrap if long)
        anchor_y = col_top - 0.142
        anchor_h = 0.060
        _draw_box(
            ax,
            x0 + 0.010,
            anchor_y,
            w - 0.020,
            anchor_h,
            facecolor="#FFFFFF",
            edgecolor=c,
            lw=0.75,
            rounding=0.007,
            zorder=3,
        )
        anchor_wrapped = textwrap.fill(col["anchors"], width=24, break_long_words=False, break_on_hyphens=False)
        ax.text(
            x0 + w / 2.0,
            anchor_y + anchor_h / 2.0,
            anchor_wrapped,
            transform=ax.transAxes,
            fontsize=7.2,
            fontweight="bold",
            color=col["text_color"],
            ha="center",
            va="center",
            linespacing=1.15,
            zorder=4,
        )

        # Three content cards per column
        card_top_start = anchor_y - 0.010
        card_gap = 0.010
        card_h = (card_top_start - col_bottom - 0.012 - 2 * card_gap) / 3.0
        for idx, (card_title, card_body) in enumerate(col["cards"]):
            cy = card_top_start - (idx + 1) * card_h - idx * card_gap
            _draw_box(
                ax,
                x0 + 0.010,
                cy,
                w - 0.020,
                card_h,
                facecolor=col["card_bg"],
                edgecolor="#C8D4DA",
                lw=0.75,
                rounding=0.007,
                zorder=3,
            )
            ax.text(
                x0 + 0.018,
                cy + card_h - 0.011,
                card_title,
                transform=ax.transAxes,
                fontsize=7.5,
                fontweight="bold",
                color=col["text_color"],
                ha="left",
                va="top",
                zorder=4,
            )
            wrapped = textwrap.fill(card_body, width=25, break_long_words=False, break_on_hyphens=False)
            ax.text(
                x0 + 0.018,
                cy + card_h - 0.038,
                wrapped,
                transform=ax.transAxes,
                fontsize=7.2,
                color=PALETTE["ink"],
                ha="left",
                va="top",
                linespacing=1.16,
                zorder=4,
            )

    # 3. Inter-volume transition arrows (clean horizontal pills in gap)
    transitions = (
        (0.298, 0.354, spec.transition_12),
        (0.646, 0.702, spec.transition_23),
    )
    for x_start, x_end, label in transitions:
        arrow = FancyArrowPatch(
            (x_start, 0.560),
            (x_end, 0.560),
            transform=ax.transAxes,
            arrowstyle="-|>,head_length=4.2,head_width=3.2",
            linewidth=1.6,
            color=PALETTE["navy"],
            zorder=5,
        )
        ax.add_patch(arrow)
        xm = 0.5 * (x_start + x_end)
        pill_fs = 5.4 if len(label) >= 5 else 6.2
        pill_w = min(0.058, max(0.046, 0.0068 * len(label) + 0.015))
        _draw_box(
            ax,
            xm - pill_w / 2.0,
            0.585,
            pill_w,
            0.036,
            facecolor="#FFFFFF",
            edgecolor=PALETTE["navy"],
            lw=0.75,
            rounding=0.005,
            zorder=5,
        )
        ax.text(
            xm,
            0.603,
            label,
            transform=ax.transAxes,
            fontsize=pill_fs,
            fontweight="bold",
            color=PALETTE["navy"],
            ha="center",
            va="center",
            zorder=6,
        )

    # 4. 14-Stage Learning Progression Ribbon
    _draw_box(
        ax,
        0.008,
        0.130,
        0.984,
        0.118,
        facecolor="#F7F9FA",
        edgecolor="#C2CED4",
        lw=0.85,
        rounding=0.009,
        zorder=2,
    )
    ax.text(
        0.018,
        0.228,
        "14-Stufen-Lernprogression (durchg\u00e4ngiger Faden ohne Leerstellen):",
        transform=ax.transAxes,
        fontsize=7.9,
        fontweight="bold",
        color=PALETTE["navy"],
        ha="left",
        va="center",
        zorder=3,
    )
    band_colors = {
        "band1": PALETTE["blue"],
        "band2": PALETTE["orange"],
        "band3": PALETTE["green"],
    }
    pill_margin = 0.014
    pill_gap = 0.0040
    n_pills = len(STAGES_14)
    pill_w = (1.0 - 2 * pill_margin - (n_pills - 1) * pill_gap) / n_pills
    pill_y = 0.138
    pill_h = 0.072
    for idx, (num, label, band_key) in enumerate(STAGES_14):
        px = pill_margin + idx * (pill_w + pill_gap)
        col_hex = band_colors[band_key]
        _draw_box(
            ax,
            px,
            pill_y,
            pill_w,
            pill_h,
            facecolor=col_hex,
            edgecolor=col_hex,
            lw=0.6,
            rounding=0.005,
            zorder=3,
        )
        ax.text(
            px + pill_w / 2.0,
            pill_y + pill_h * 0.68,
            f"{num}",
            transform=ax.transAxes,
            fontsize=8.0,
            fontweight="bold",
            color="white",
            ha="center",
            va="center",
            zorder=4,
        )
        ax.text(
            px + pill_w / 2.0,
            pill_y + pill_h * 0.27,
            label,
            transform=ax.transAxes,
            fontsize=6.8,
            color="#FFFFFF",
            ha="center",
            va="center",
            zorder=4,
        )

    # 5. Model variants & provenance footer strip
    _draw_box(
        ax,
        0.008,
        0.008,
        0.984,
        0.114,
        facecolor="#FAF4F8",
        edgecolor="#9F1239",
        lw=1.0,
        rounding=0.009,
        zorder=2,
    )
    def _visual_len(token: str) -> int:
        # Mathtext delimiters ($...$) and braces do not occupy glyph width.
        return len(re.sub(r"[$^{}\\]", "", token))

    lines_var: list[str] = []
    cur_words: list[str] = []
    cur_len = 0
    for word in spec.variants_note.split():
        wlen = _visual_len(word)
        add_len = wlen if not cur_words else wlen + 1
        if cur_words and cur_len + add_len > 100:
            lines_var.append(" ".join(cur_words))
            cur_words = [word]
            cur_len = wlen
        else:
            cur_words.append(word)
            cur_len += add_len
    if cur_words:
        lines_var.append(" ".join(cur_words))
    wrapped_variant = "\n".join(lines_var)
    ax.text(
        0.018,
        0.065,
        wrapped_variant,
        transform=ax.transAxes,
        fontsize=7.35,
        color=PALETTE["ink"],
        ha="left",
        va="center",
        linespacing=1.18,
        zorder=3,
    )

    saved = save_figure(
        fig,
        spec.figure_id,
        COMMON_DIR,
        formats=("pdf", "svg"),
        title=spec.description_ascii,
        description=spec.description_ascii,
        close=True,
    )
    # Preserve the rendered accents and units in an ASCII XML source.
    svg = saved["svg"]
    svg.write_bytes(svg.read_text(encoding="utf-8").encode("ascii", "xmlcharrefreplace"))
    pdf_path = saved["pdf"]
    print_w, print_h = _pdf_mediabox_pt(pdf_path)
    return {
        "spec": spec,
        "pdf_path": pdf_path,
        "svg_path": saved["svg"],
        "print_width_pt": print_w,
        "print_height_pt": print_h,
        "pdf_sha256": _sha256(pdf_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--figures-only",
        action="store_true",
        help="Regenerate SVG/PDF figures only without modifying CSV registry or manifest/registry JSON.",
    )
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="Optional subset of figure_id or example_id (e.g. fig_LB_03_map LB-05).",
    )
    args = parser.parse_args(argv)
    only_set = set(args.only) if args.only else None

    git_commit = _git_commit()
    csv_rows: list[dict[str, str]] = []
    manifest_records: list[dict[str, Any]] = []
    v11_records: list[dict[str, Any]] = []
    summaries: dict[str, Any] = {}

    for spec in MAP_SPECS:
        if only_set is not None and spec.figure_id not in only_set and spec.example_id not in only_set:
            continue
        lb_json = LEITBEISPIEL_DIR / f"{spec.example_id}.json"
        lb_payload = common.read_json_ascii(lb_json)
        lb_errs = common.validate_leitbeispiel_spec(lb_payload, source=lb_json.name)
        if lb_errs:
            raise RuntimeError(f"Invalid Leitbeispiel spec {lb_json}: {lb_errs}")

        rendered = render_learning_map(spec)
        pdf_rel = rendered["pdf_path"].relative_to(REPO_ROOT).as_posix()
        pw = f"{rendered['print_width_pt']:.2f}"
        ph = f"{rendered['print_height_pt']:.2f}"

        csv_rows.append(
            {
                "figure_id": spec.figure_id,
                "generator_script": GENERATOR_REL,
                "input_data_paths": spec.input_data_paths,
                "traceability_id": spec.traceability_id,
                "band": "I-III",
                "chapter": spec.example_id,
                "print_width_pt": pw,
                "print_height_pt": ph,
                "visual_check_status": "pending_w05_w08",
                "legacy_migrated_ids": "",
                "superseded_note": "",
            }
        )

        manifest_records.append(
            {
                "artifact_id": spec.traceability_id,
                "artifact_type": "figure",
                "book_section": spec.example_id,
                "command": ["python3", GENERATOR_REL],
                "config_path": GENERATOR_REL,
                "data_path": pdf_rel,
                "data_sha256": rendered["pdf_sha256"],
                "experiment_id": f"m9_learning_map_{spec.example_id.lower().replace('-', '_')}",
                "figure_id": spec.figure_id,
                "git_commit": git_commit,
                "notes": spec.description_ascii,
                "seed": SEED,
                "solver_id": spec.solver_id,
                "solver_version": "argesim-v11-m9",
                "verified_utc": VERIFIED_UTC,
            }
        )

        v11_records.append(
            {
                "figure_id": spec.figure_id,
                "figure_type": "Cross-volume learning maps",
                "concept": spec.description_ascii,
                "didactic_purpose": (
                    f"Visualize all 14 learning-progression stages and cross-volume anchors "
                    f"for {spec.example_id} across Band I, II, and III."
                ),
                "source_code": GENERATOR_REL,
                "data_provenance": (
                    "docs/quality/grand_revision/traceability/manifests/m9_fig_maps.json"
                ),
                "related_equation": spec.related_equation,
                "related_example": spec.example_id,
                "book_location": f"Band I-III Leitbeispiel-Uebersicht ({spec.example_id})",
                "author": "Architecture & Visual Mapping Engineer (WP-M9-01)",
                "independent_reviewer": "pending_reviewer_g_and_i",
                "verification_result": "pending",
            }
        )

        summaries[spec.figure_id] = {
            "example_id": spec.example_id,
            "pdf": pdf_rel,
            "svg": rendered["svg_path"].relative_to(REPO_ROOT).as_posix(),
            "print_width_pt": rendered["print_width_pt"],
            "print_height_pt": rendered["print_height_pt"],
            "pdf_sha256": rendered["pdf_sha256"],
        }

    if not args.figures_only:
        csv_columns = [
            "figure_id",
            "generator_script",
            "input_data_paths",
            "traceability_id",
            "band",
            "chapter",
            "print_width_pt",
            "print_height_pt",
            "visual_check_status",
            "legacy_migrated_ids",
            "superseded_note",
        ]
        with BAND0_CSV_PATH.open("w", encoding="ascii", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=csv_columns, lineterminator="\n")
            writer.writeheader()
            for row in csv_rows:
                writer.writerow(row)

        manifest_payload = {
            "schema_version": "1.0",
            "generated_utc": VERIFIED_UTC,
            "records": manifest_records,
        }
        common.write_json_ascii(MANIFEST_PATH, manifest_payload)

        valid_recs, reg_errs = common.validate_figure_registry(
            {"figures": v11_records},
            source="learning_maps_registry.json",
        )
        if reg_errs or len(valid_recs) != 9:
            raise RuntimeError(f"Invalid 12-field learning_maps_registry: {reg_errs}")
        common.write_json_ascii(
            LEARNING_MAPS_REGISTRY_PATH,
            {
                "schema_version": "1.0",
                "generated_utc": VERIFIED_UTC,
                "work_package": "WP-M9-01",
                "figures": v11_records,
            },
        )

    print(json.dumps(summaries, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
