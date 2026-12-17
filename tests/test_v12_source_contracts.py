"""Offline v12 source checks, with no build, training or CFD run."""

import ast
import cmath
import csv
import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path
from statistics import median
from zipfile import ZipFile
from xml.etree import ElementTree

from argesim_benchmarks.runner import CONTRACTS
from argesim_benchmarks.solvers.sciml.diagnostics import ComputeBudgetRecord
from nsa_devs.calendars import LadderQueue
from nsa_devs.hypertime import HyperTime

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "book/canonical"
QUALITY = ROOT / "docs/quality/didactic_excellence"


def test_workflow_and_balance_checks_survive_blind_extraction(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    def algorithm(chapter):
        path, = (CANONICAL / "band1").glob(f"ch{chapter:02}_*.tex")
        target = tmp_path / str(chapter)
        extract_blind_algorithm_bundle(path, output_dir=target, root=ROOT)
        return (target / path.stem / "algorithm_spec.md").read_text(encoding="ascii")

    workflow = algorithm(1)
    assert r"\log_2(D(h)/D(h/2))" in workflow
    for condition in (
        "eine Referenzfolge",
        "identische Ereigniskennungen in derselben Reihenfolge",
        "aller Wiederholungen",
        r"jedes Paar endlicher Zeiten $\abs{t_i-t_i^{\rm ref}}\le\delta_t$",
    ):
        assert condition in workflow, condition
    model = algorithm(2)
    assert r"\dot{B}_{\mathrm{ein}}-\dot{B}_{\mathrm{aus}}+\Sigma_B" in model
    assert r"i^+-i^-=(\Usrc^+-\Usrc^-)/\Rres" in model
    assert r"\partial g/\partial z" in model


def _check_algorithm_excerpts(tmp_path, volume, requirements):
    """Check the text available to a reader without the adjoining chapters."""
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
        verify_blind_bundle_isolation,
    )

    missing = {}
    for number, fragments in requirements.items():
        chapter, = (CANONICAL / f"band{volume}").glob(f"ch{number:02}_*.tex")
        target = tmp_path / chapter.stem
        extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
        assert not verify_blind_bundle_isolation(target)
        excerpt = "\n".join(
            (target / name).read_text(encoding="ascii")
            for name in ("algorithm_spec.md", "prerequisites.md")
        )
        absent = [part for part in fragments if part not in excerpt]
        if absent:
            missing[chapter.stem] = absent
    assert not missing, missing


def test_autonomous_time_and_bounded_step_proposal_in_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 1, {
        4: (r'festes, endliches und zul\"assiges Zeitargument $t_\ast$',),
        6: (
            r'0<\hmin\le\hmax<\infty', r'$E=0$ den Faktor $g=5$',
            r'\hstep\leftarrow\mathrm{clip}(\hmin,\hmax,g\hstep)',
            'exakte Produkt der gespeicherten Werte vor dem Runden',
        ),
    })
    h = 6e307
    assert math.isinf(5 * h)
    assert float(min(5 * Fraction(h), Fraction(h))) == h


def test_physical_times_and_calendar_limits_in_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        15: (
            r'verschiedene Zeiten $t_L<t<t_R$', r'$\theta_t=(t-t_L)/\Delta t$',
            r'Teile $[t_L,t_R]$', 'nur innere Probenzeiten',
            'wie bei Brent aus der gerundeten Zeit',
        ),
        19: (
            r'$N>2B$ und $B<B_{\max}$', r'$0<N<B/2$ und $B>B_{\min}$',
            'Absage ohne Halbierung', r'entfernt der Aufrufer aus \texttt{Bottom}',
            r'die Wurzel, wie sie ung\"ultig ist', 'Nur wenn der Heap danach leer ist',
        ),
    })


def test_transport_and_profile_conventions_in_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        26: (
            r'A(c)=\eta b\dy\sum_j v_x c_{N_x,j}', r'h\bigl(A(c)+A(Y)+4A(Z)\bigr)/6',
            r'+M_{\rm aus}^n=\dot m t_n', r'\dd a/a=2\,\dd s/s',
            '$6400$ und $12800$', 'keine feste Fehlerschranke',
        ),
        27: (
            'Berichte beide Fehler je Paar', r'Referenzdifferenz $\Delta_4 r$',
            r'Bei Nullnenner entf\"allt der relative Wert',
            r'Zuw\"achse haben keine eigene Bestehensgrenze',
            r'$x_j=j/(N-1)$ und $y_i=i/(N-1)$',
        ),
    })


def test_model_reduction_and_control_decisions_in_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        32: (
            r'a_k\ge\|\exp(h_k\mat{A})\|_2', 'e_{k+1}=a_ke_k+d_k',
            r'$v+\delta\le B$', r'$v-\delta>B$', r'sonst als ungekl\"art',
            r'\eta_r\ge (1-\varepsilon_{\mathrm{POD}})-10^{-15}',
            'exakte Gleichheit mit null', r'Rundungsreste z\"ahlen mit',
            'PBH-Befund allein', 'instabilen unbeobachtbaren Modus',
            r'(\mat{S}_k+\mat{S}_k\transpose)/2', 'gescheiterter Cholesky-Zerlegung',
        ),
        33: (
            r'$\tilde x_k$ eines separaten Beobachters',
            r'$x_{\mathrm{ref}}=(y_{\mathrm{ref}},0,0,0,0)\transpose$',
            r'\normt{\tilde{\statevec{x}}_k - \hat{\statevec{x}}_{k|k-1}^{\mathrm{surr}}}{2}',
            r'\varepsilon_D=64d\,2^{-52}', r'\max_{ij}|V_{ij}-V_{ji}|\le\varepsilon_D',
            r'\lambda_{\min}(W)\ge-\varepsilon_D', r'\lambda_{\min}(W)>0',
            r'0\le\tau_M<1', r'\sigma_i>\tau_M\sigma_{\max}',
            'bei Rang null $z=0$', 'vollen Rang', r'Residuum stets am urspr\"unglichen $M$',
        ),
        34: (
            r'$\Score\le1$ nach \eqref{eq:III_12_score}',
            r'zul\"assige Ereignisfolge schon auf dem Ausgangsgitter', 'auf jeder Stufe jeder Reihe',
            'die genannte Reihenfolge', 'Training und Test sind Pflicht',
            'Validierung bei datenbasierter Modell- oder Checkpointwahl',
            'Kalibrierung bei der Intervallbildung', 'mindestens einen Fall',
            'protokollierten vorigen Stellwert $u_{-1}$', '(zuerst gegen null)',
            'Amplitude und Rate jeweils $10^{-9}$', 'ihrer Endfehlergrenze',
            'Vergleich in der Maximumsnorm',
        ),
    })


def test_calendar_at_limits_and_refill_after_cancellation():
    from nsa_devs.calendars import CalendarQueue

    def insert(queue, time):
        return queue.push(HyperTime.at(time), str(time), lambda: None)

    fixed = CalendarQueue(initial_buckets=4, min_buckets=4, max_buckets=4)
    for t in range(10):
        insert(fixed, t)
    for t in range(9):
        assert fixed.pop().time == HyperTime.at(t)
    assert fixed.telemetry.resizes == 0

    # After cancellation one live entry remains. Compaction requires >66 slots.
    for slots in (66, 67):
        queue = CalendarQueue(initial_buckets=4)
        kept, other = insert(queue, 0), insert(queue, 1)
        for t in range(2, slots):
            queue.reschedule(other, HyperTime.at(t))
        assert queue.cancel(other)
        assert queue.telemetry.resizes == int(slots > 66)
        assert queue._slot_count == (1 if slots > 66 else slots)
        assert queue.pop() is kept

    ladder = LadderQueue(threshold=2, max_rungs=2, max_buckets=4)
    entries = [insert(ladder, t) for t in (0, 20, 40, 60)]
    assert ladder.peek() is entries[0] and ladder.cancel(entries[0])
    assert len(ladder._bottom) == 1 and not ladder._bottom[0].is_live()
    assert ladder.peek() is entries[1] and ladder.telemetry.stale_skips == 1
    assert [ladder.pop() for _ in range(3)] == entries[1:]


def test_brent_iteration_budget_depends_on_interval_width():
    from argesim_benchmarks.solvers.roots import IntegrationError, brentq

    text = next((CANONICAL / "band2").glob("ch15_*.tex")).read_text(encoding="ascii")
    assert r"Anfangsbreite $1$ gen\"ugen $39$ Halbierungen" in text
    assert 2.0**-40 <= 1e-12 < 2.0**-39
    assert r"gilt danach $c=b$" in text and r"\texttt{previous} null" in text
    assert r"selbst f\"ur eine Gerade $100$ Schritte zu wenig" in text

    def linear(x):
        return x - 1.0

    try:
        brentq(linear, -1e308, 1e308, tol=1e-12)
    except IntegrationError as error:
        assert "maxiter" in str(error)
    else:
        raise AssertionError("Recheck the documented iteration limit for this bracket")
    root = brentq(linear, -1e308, 1e308, tol=1e-12, maxiter=1100)
    assert abs(root - 1.0) <= 1e-12


def test_pdes_reconstruction_includes_edge_defaults_and_lazy_time(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        20: (
            "des sendenden LP (Vorgabe $(0,0)$)", "Ein Kantenwert hat Vorrang",
            "vor der Endzeitfilterung alle Ausgaben", "weder eine deklarierte Kante noch einen Lookahead",
            "eine geordnete Liste von Ausgaben", r"Absender-ID (anfangs \texttt{None})",
            r"Zeit, Priorit\"at, Nutzlast, Absender-ID und Kausal-ID",
            r"ihre Lieferzeit $t_{\mathrm{emit}}$",
        ),
    })


def test_time_warp_checks_all_outputs_without_conservative_edges():
    from unittest import TestCase
    from nsa_devs.pdes import (
        ConservativePdesEngine, InitialPdesEvent, LogicalProcessSpec, PdesModel, TimeWarpPdesEngine,
    )

    def model(extra):
        def send(state, time, payload, sender):
            return state, [(1, HyperTime.at(1, 1), payload), *extra]

        def accept(state, time, payload, sender):
            return (payload, sender), ()

        specs = [LogicalProcessSpec(0, 0, send), LogicalProcessSpec(1, None, accept)]
        return PdesModel(specs, [InitialPdesEvent(0, HyperTime.at(1), "data")])

    with TestCase().assertRaisesRegex(ValueError, "undeclared"):
        ConservativePdesEngine(model([])).run(until=1)
    with TestCase().assertRaisesRegex(TypeError, "priority"):
        TimeWarpPdesEngine(model([(1, HyperTime.at(2), "late", True)])).run(until=1)
    result = TimeWarpPdesEngine(model([])).run(until=1)
    assert result.final_states[1] == ("data", 0)
    assert [row.causal_id for row in result.trace] == [(0,), (0, 0)]
    assert [row.sender_lp for row in result.trace] == [None, 0]


def test_adaptive_observations_and_equilibrium_in_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 1, {
        1: (
            "Ist ein Wert von $Q$ oder die Differenznorm nicht endlich",
            "brechen Sie die Probe sofort mit offenem Befund ab",
        ),
        2: (
            r'm\"ussen alle Residuen exakt null sein',
            "jeden Residuenvektor wie in Schritt~5 mit seiner skalierten Maximumsnorm",
            "der vorab festgelegten Toleranz",
        ),
    })
    assert math.isinf(1e308 - (-1e308))
    assert 0.25 / 2 == 0.125 < math.nextafter(0.25, 1.0) / 2


def test_rhs_disturbances_and_event_validation_in_excerpts(tmp_path):
    from argesim_benchmarks.solvers.roots import IntegrationError

    assert IntegrationError.__bases__ == (RuntimeError,)
    _check_algorithm_excerpts(tmp_path, 2, {
        11: (
            r"erbt unmittelbar von \texttt{RuntimeError}",
            r"$(t'_k,\statevec{v}'_k)\ne(t_m,\statevec{u}_m)$",
            "Bei Gleichheit melde einen Eingabefehler",
        ),
        12: (
            r"einen falschen Typ mit \texttt{TypeError}",
            r"eine falsche Dimension mit \texttt{ValueError}",
            r"erbt direkt von \texttt{RuntimeError}", "fehlendem Zeitfortschritt",
            r'unerf\"ullbarer Mindestschrittbedingung', "Die Ereignisregel garantiert",
            r"Aufrufbarkeit von $\statevec{f}^+$", "Werte die linke Steigung nicht erneut aus",
            r'beim ersten regul\"aren Aufruf, der bei $t_*=\tend$ entf\"allt',
        ),
    })


def test_mliqss_partner_trial_and_equilibrium_in_excerpt(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        18: (
            r"Partnervorschlag $q_j^{\mathrm{test}}$ aus $x_j$ mit Randversatz $\pm\dq_j$",
            r"J_{ij}(q_j^{\mathrm{test}}-q_j)",
            r"\dot q_i^*=a q_i^*+u_i",
            r"\tdot q_i^*=a q_i^*+u_i",
        ),
    })


def test_calendar_solution_counts_slots_discarded_at_rebuild():
    from nsa_devs.calendars import BinaryHeapCalendar, IndexedHeapCalendar

    part = _solution_part("appE_band2_loesungen.tex", "II_9_1")
    for calendar, expected in ((BinaryHeapCalendar(), 1033), (IndexedHeapCalendar(), 0)):
        handles = [calendar.push(HyperTime.at(i), str(i), lambda: None) for i in range(1000)]
        handle = handles[0]
        for call in range(1, 1201):
            handle = calendar.reschedule(handle, handle.time.after_finite(1001))
            assert calendar.telemetry.stale_skips == (0 if call <= 1032 else expected)
    assert r"\texttt{stale\_skips} von $0$ auf $1033$" in part
    assert r"\texttt{stale\_skips} = 0" in part


def test_calendar_solution_charges_both_pop_and_updates():
    part = _solution_part("appE_band2_loesungen.tex", "II_9_4")
    chapter = next((CANONICAL / "band2").glob("ch19_*.tex")).read_text(encoding="ascii")
    cost = r"(b + u + z)\log(2 + M_{\max}) + a"
    assert cost in chapter.split(r"\label{eq:II_9_bag_cost}")[0]
    assert cost in part and "lokale Gleichungen und Wurzelsuche" in part
    assert "einer RHS-Auswertung je beeinflusstem Nachbarn" in part and "$z=0$" in part
    assert r"7\log_2(10\,000)\approx93" in part
    assert r"im vereinfachten Modell je Operation $\log_2(100)$" in part
    assert r"mehr als $100$ Pl\"atze" in part and "Entfernen und der Neuaufbau" in part
    assert round((1 + 6) * math.log2(10000)) == 93


def test_model_and_solver_decisions_survive_blind_extraction(tmp_path):
    _check_algorithm_excerpts(tmp_path, 1, {
        1: (r"d+U\le L", "d-U>L", "D(h/2)/(2^p-1)"),
        2: ("skalierten Maximumsnormen", r"Singul\"arwert"),
        3: (
            "ZeroDivisionError", "OverflowError", r"left\_value", r"right\_value", "diagnosis",
            r"brentq(f, a, b, tol=1e-12, maxiter=100, *, return\_bracket=False)", "Funktion $g$",
        ),
        4: (r"Zugeh\"origkeit zum Definitionsbereich", r"\varepsilon\ge0"),
        5: (r"a_{ij}=0", r"\tzero\le\tend", r"Speichere $(\tzero,\statevec{y}_0)$"),
        9: (
            r"M=M_{\max}", r"a>\varepsilon_g", r"a<-\varepsilon_g", "Konfliktdiagnose",
            "akzeptierten Endpunkt", r"ohne W\"achter zu testen", r"$t_n<t_{n+1}\le T$", r"vom Grad h\"ochstens drei",
            r"\statevec{p}(j)=\statevec{x}_{n+j}",
            r"\statevec{p}'(j)=\hstep\,\statevec{f}_{\sigma}", "2^{-48}",
        ),
        10: (r"\abs{R(h\lambda)}\le1", r"\sum_i\abs{u_{i+1}^{n+1}-u_i^{n+1}}", "DAE-"),
    })


def test_solver_and_calendar_rules_survive_blind_extraction(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        11: (r"\texttt{operator new}", r"$(t'_k,\statevec{v}'_k)$", r"(2\hstep)^5/120+32\cdot 2^{-52}"),
        12: (
            r"\atol_i>0", r"\rtol>0", r"$\alpha_{\max}=5$", r"\max(\hmin,\hstep/2)",
            "positiv darstellbare Gewichte", r"ohne Ausnahme nach $+\infty$", "mit $E_n=0$ akzeptiert",
            "eine endliche Fehlerkomponente rechnerisch null bei",
        ),
        13: (
            r"\mat{M}\statevec{x}=\statevec{b}", r"Spalten $1,\dots,k-1$", "SVD-Pseudoinverse",
            r"T=\eta_k", r"\gamma=0{,}435866521508459", "v_j/w_j", r"/(2\delta_j)",
        ),
        14: (r"k=K_{\max}", r"\binom{k}{j}/j", r"1+(k+1)\alpha_0"),
        15: (r"d_{c,\mathrm{Brake}}=100000", r"u>\varepsilon_g", "HybridReset", r"2^{-48}"),
        16: (r"(a+\ta_j,0)", "(a,m+1)", r"\ta_j=\infty", "RuntimeError"),
        17: (
            r"j=1-p,\ldots,p-1", "Sturm-Kette", r"r_i\abs{y_{0,i}}",
            r"$\abs{x_j(0)-q_j(0)}\ge\dq_j$", "die obere Grenze", "fehlenden Zeitfortschritt",
            "zweiten Verarbeitung desselben Index",
            "reellen algebraischen Zahlen", "die obere Grenze nur als Schranke",
            r"Bilde $t_j=\tau_j+s$ exakt", r"zum Vergleich mit $\tend$",
            "nur exakt gleiche Termine", r"Runde $\tau_j+s$",
            r"nicht gr\"o{\ss}er als $\tau_j$ nach derselben Rundung",
            r"exakte Differenz $t_*-\tau_j$", "Rand mit seinem Vorzeichen",
            r"vor dem \"Uberschreiben",
        ),
        18: (
            "Nullpolynom", r"256\,\macheps", r"$(p-1)!$", "alle berechneten Koeffizienten null sind",
            "vor der Rundung auf", r"Richtungswartezeit $+\infty$", r"$\hat d_i(s)=2^{-47}(1-s)$",
            "$50/49$", "eine echte Nullstelle",
            r"(a^2 q^*_{i,1}+a u_1)s", "48/2401+s/49",
        ),
        19: (r"next\_seq()", "2N+64", "0<N<B/2", "2048", "vor dem Bereinigen"),
        20: ("(a+b,n)", "(a,m+n)", r"j\bmod m", "ohne Ordnungspfad",
             "ab dem betroffenen Checkpoint"),
        21: (r"\label{eq:II_11_feq}", r"\label{eq:II_11_momente}", r"0<\omega<2", r"y+c_{iy}=N"),
        22: (r"physical\_cores", "smt", "p>l", "Quotienten $0/0$"),
    })


def test_benchmark_and_operator_rules_survive_blind_extraction(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        23: ("identische Messpaare", r"T_{p,s}>T_{\max}", r"a_i\le\tau_i\le b_i"),
        24: (r"Sto{\ss}budget", r"$0\le e\le1$", r"\varepsilon_x", r"\Delta t_{\min}=0"),
        25: (r"n\ge B", r"m_e\ge0", "m_e=m+1", "m_e=0"),
        26: (
            r"F_{i+1/2}=v_x(c_i+s/2)-D_x z/\dx", r"G_{j+1/2}=-D_y",
            r"(F_- - F_+)/\dx+(G_- - G_+)/\dy+Q-\lambda c", r"N_x\ge 2m+1",
            r"N_y\ge 3", r"Z=(3c+E(Y))/4", r"c^{n+1}=(c+2E(Z))/3",
        ),
        27: (
            r"88\,521{,}4", r"n_{65}=n/4", r"n_{65}=n\cdot65/257", "(i/4,j/4)", r"\mat{\Phi}_{24}A(n,\Rey)",
            r"\sum_p\|r_p\|_2^2", r"\max_p\|e_p\|_2", r"\statevec{u}(n-4)",
        ),
        28: (r"p\ge2", "(n-1)a", "Rohzeiten", "SHA-256"),
        29: (r"J_0=J_1=0", r"J_{n-2}", r"L\transpose r", r"\theta+D^{-1}p", "10^{-5}I_4"),
        30: (
            r"\max(\hat\sigma,10^{-6})", r"k=\lceil(n+1)(1-\alpha)\rceil", r"$k>n$",
            r"\max(\|y\|_2,10^{-12})", r"2P\max(1,\lfloor M/2\rfloor)", "SHA-256 der Eingabebytes",
            r"\texttt{0.55 * N}", r"\texttt{0.28 * N}", "$61/15/16/18$",
            "mit Seed 2028 neu", "immer Gleichstand",
            r"F\"ur $C>0$ und $s\le0$", "Bei $C=0$ und $s=0$", "bei $C=0$ und $s<0$",
        ),
        31: (r"\max(10^{-6},\tau_1)", r"k_{\rm cut}=\max(1,\lfloor m/2\rfloor)", r"<0{,}999"),
        32: (r"\label{eq:III_10_galerkin_rom}", "Gesamtenergie null", r"\lambda_{\min}(\covP)<-\varepsilon_P"),
        33: (r"\mat{\Phi}_k=", r"\statevec{g}&=", r"\Pi(U-HU-g)", r"e_{\mathrm{surr},0}=0", "10^{-10}"),
        34: (
            r"\label{eq:III_12_score}", r"\lceil(n+1)(1-\alpha)\rceil", "Austauschbarkeit", "Machzahl",
            "geordnete Liste", "ersten Listeneintrag", "bei mehreren Treffern",
            "alle ermittelten Merkmale",
            r"\texttt{esdirk32}", "stoppe mit Diagnose",
        ),
    })


def test_rk_and_event_boundary_rules_in_the_extracted_algorithms(tmp_path):
    _check_algorithm_excerpts(tmp_path, 1, {
        1: (
            "Toleranzen im zweiten Lauf durch zehn", r"\abs{t_i-t_i^{\rm ref}}\le\delta_t",
            "Wiederholungen", "keine globale Fehlerschranke",
        ),
        2: (
            r"D_g^{-1}(\partial g/\partial z)D_z", r"\max_i(\abs{r_i}/s_i)",
            r"\min_{\|v\|_2=1}\|Jv\|_2", "einmaliges Ableiten",
            r'positive Schwelle strikt \"ubersteigen',
        ),
        4: (
            "jedes neu berechnete", "bevor du Feld oder Jacobi-Matrix",
        ),
        5: (
            r"\tau_A\ge0", "mit aufsteigendem $j$", r"t_+=\tend", r"r\le\hstep_{\mathrm{nom}}",
            "$t_i=t_+$", r"t \leftarrow t_+",
        ),
        6: (
            r"\tau_A\ge0", "mit Rundung nach jeder Addition",
            "exakt gleichen gespeicherten Werten", "identischer Auswertungszeit",
        ),
        9: (
            "gib diese Mitte", "nur bei Zahlengleichheit", "fasst keine Ereignisse zusammen",
        ),
        10: (
            "P_5(z)+z^6/600", "R(z)=P_3(z)", "an einer Mode", "mindestens zwei Gitter",
            "mindestens zwei Schrittweiten", r'letzte \"Anderung',
        ),
    })


def test_solver_and_parallel_event_inputs_in_the_extracted_algorithms(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        11: (
            r"Teste zur Zeit $\tzero$", "zwei fehlerhaften Testfunktionen", "$d+1$ Nullen",
            "eigenem Speicher", r'unabh\"angig von $P$ ein skalares Testproblem',
        ),
        12: (
            "Folgezustand und Feld", r"Bei $t=\tend$ ende", r"$\mathrm{evals}$ um eins",
            r'des vollst\"andigen Versuchs',
        ),
        15: (
            "$N=600$", "durch Multiplikation mit dem ganzen", r"> \texttt{BrakeTimeout}",
            "geschlossenen Intervalls", r"s_{\mathrm{Sek}} &= b - \frac{(b-a)v}{v - u}",
            r"left\_value", "gerundeten Quotienten", "nichtendlicher Funktionswert",
            r"$N_{\max}=100$", r"exact\_guard\_zero", r"time\_tolerance", r"$k\leftarrow0$",
            "Bei unbekanntem Modus",
        ),
        16: (
            r"e_j=\ta_j=0", "Gleichheit beider Zeitanteile", "auch die Mikroschritte", "math.inf",
            "Planung in der Vergangenheit", "sie trennt keinen Beutel",
            r'Zeitpaar, Priorit\"at und Sequenznummer',
        ),
        17: (
            "eine Bibliothek voraus",
            "alle verschiedenen reellen Wurzeln im angegebenen Intervall", "ohne Zwischenrundung",
            r"\tend=\tau_j+1/2", "$r_{i,k}$", r"Endwerte $x_i(\tend)$",
            r'W\"ahle die kleinste positive Wurzel $s$',
            r'alle verschiedenen reellen Wurzeln, auch Ber\"uhrungen',
            "bei Gleichstand zur geraden", r'Die gerundeten Werte dienen nur dieser Pr\"ufung',
            "ob $x_i(0)-q_i(0)$ exakt dem gespeicherten Rand", r"setze $\tau_j\leftarrow t_*$",
            r"den Eintrag $(\tau_j+s, j, \mathrm{ver}_j)$ ein",
            r"Kalender leer oder $t_* \ge \tend$",
            r"Kalendereintrag $(\tau_j+s, j, \mathrm{ver}_j)$ ein",
            r"um die exakte Differenz $t_*-\tau_j$",
        ),
        18: (
            r"endliche Gleichzeitigkeitstoleranz $\tau\ge0$", "Vorgabe im Rechenkern $10^{-12}$",
            r"D_m(s^k)-A_{\alpha\beta}D_m b_k", r"\delta_{m0}X_\alpha",
            "ohne Division durch $m!$", r'erste zul\"assige Zeile',
        ),
        19: (
            "Suchindex $c=0$", r"$b\ge c$", "auch bei leerem Fach", "ersten lebenden Rest",
        ),
        20: (
            r'Index in der vom \"Ubergang zur\"uckgegebenen Folge', "ab null vor jeder Filterung",
            "nur das eigene Tripel", "dieselben Ausgabepositionen",
            "nichtnegativer rationaler Makrozeit", "einzelne Schleife", r"\texttt{msg\_id}",
            "beim Rollback nie", r'beh\"alt ihre ID',
        ),
    })


def test_study_inputs_and_certificates_in_the_extracted_algorithms(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        23: (
            "in beiden Fronten", "jenseits des Zeitbudgets", r"accuracy\_miss",
            r'Beide Vermerke k\"onnen gemeinsam auftreten',
        ),
        27: (
            "$f_k=w_k$", "beider Ecken", r"$z_k=f_{\bar k}$", r"f_k^{\rm neu}(x)=z_k(x)",
            "auch bei $n=0$", r"$2\cdot257^2$ Zeilen", "$2(257i+j)+c$", "alle Wandknoten",
            "durch $U_0$ normiert",
        ),
        28: (
            r"raw\_seconds", r"iqr\_seconds", r"ensure\_ascii=True", "ohne Vorrundung",
            "keine festen Klassengrenzen", r"\karpflatt(p)=0", r"\karpflatt(p)=1",
        ),
        29: (
            r'f\"unf endlichen Wertepaaren', r"sampling\_hz", "thickening",
            r'Dateipr\"ufsumme der Quelle bleibt getrennt', r"\lfloor bN\rfloor",
            "u_{n-1},u_{n-2}", "lasse wieder $E$ aus",
        ),
        30: (
            "PCG64", "permutation", "geordneten ID-Listen", "float32", "nativer Bytefolge",
            "$3/1/1/1$", "$0{,}4$ Zeiteinheiten", "$N=59$",
        ),
        31: (
            "ohne Normierungsfaktor", r"fallback\_triggered", r"blend\_alpha", "$0{,}9995$",
        ),
        32: (
            r"$\tdot{\podcoord}$ an jedem Knoten direkt",
            r"$\tdot{\statevec{x}}=\mat{A}\statevec{x}", "demselben RK4",
        ),
        33: (
            "Korrekturvektor", r"I_{-1}=\{u_{\rm prev}\}", "$s=(b-a-d)/2$", "Projektionsfehler",
            "60 Verdopplungen", "W&=I+GY", r"\rho(A-BK)<1-10^{-12}", "$J=I-KC_a$",
            "Melde dann den Zielfehler", "ganzen Horizont", "Winkelgeschwindigkeit",
        ),
        34: (
            r"\varepsilon_P\ge0", "Endfehlergrenze", "zuerst gegen null",
            "asymptotische Konvergenz", r'Summe h\"ochstens $\budget_j$', "gemeinsamer Endpunkt",
        ),
    })


def test_row_rounding_and_shortened_rk_endpoints():
    # A left fold and a single correctly rounded sum can disagree.
    row = (1 / 6, 2 / 3, 1 / 6)
    partial = 0.0
    for term in row:
        partial += term
    assert partial == math.nextafter(1.0, 0.0)
    assert math.fsum(row) == 1.0
    assert 0.0 < 1.0 - partial <= 1e-14
    perturbed = (*row[:2], math.nextafter(row[2], math.inf))
    assert abs(math.fsum(perturbed) - 1.0) <= 1e-14
    assert perturbed != row  # Row consistency does not imply the FSAL identity.
    t, end = -1.0, 2.0**-54
    assert end - t == 1.0
    assert t + (end - t) == 0.0 < end


def test_modal_stability_from_the_advancing_tableaux():
    # Evaluate y' = z y for a unit step from y=1, with exact printed fractions.
    chapter, = (CANONICAL / "band1").glob("ch06_*.tex")
    lines = chapter.read_text(encoding="ascii").splitlines()

    def entries(line):
        return [Fraction(item.strip() or "0") for item in line.rstrip("\\ ").split("&")[1:]]

    for order, stages in ((3, 4), (5, 7)):
        index, = (i for i, line in enumerate(lines) if rf"\statevec{{b}}^{{[{order}]}}" in line and "&" in line)
        weights = entries(lines[index])
        rows = [line for line in lines[:index] if "&" in line][-stages:]
        table = [entries(line) for line in rows]
        for line, row in zip(rows, table, strict=True):
            assert sum(row) == Fraction(line.split("&", 1)[0].strip())
        assert len(table) == len(weights) == stages
        assert table[-1] == weights
        for z in range(-5, 3):
            values = []
            for i, row in enumerate(table):
                assert len(row) == stages and not any(row[i:])
                values.append(1 + z * sum(a * y for a, y in zip(row[:i], values, strict=True)))
            actual = 1 + z * sum(b * y for b, y in zip(weights, values, strict=True))
            expected = sum(Fraction(z**k, math.factorial(k)) for k in range(order + 1))
            if order == 5:
                expected += Fraction(z**6, 600)
            assert actual == expected
            if z == -3:
                assert (abs(actual) <= 1) == (order == 5)


def test_hybrid_excerpt_specifies_stored_calibration_and_field_cast(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        31: (
            "Zahlenformat der beiden Modellpuffer vor (hier Binary32)",
            r'Eingabewerte in Binary64 und die Vorw\"artstransformation ohne Normierungsfaktor',
            "Trainings-RMS und HF-Anteil in Binary64",
            "runde beide erst beim Speichern auf das jeweilige Pufferformat",
            "im Score die gespeicherten Werte", "im Format des RMS-Puffers",
            r"Gewichte $<0{,}999$", r"Ab $0{,}999$ bleibt die rohe Ausgabe",
            r'ins Zahlenformat des R\"uckfallfeldes',
            r'Gewicht vor der Umwandlung f\"ur die Feldmischung',
        ),
    })
    # Four constant fields, the last one one binary32 step below 5.
    power = (3 * 25 + (5 - Fraction(1, 2**21))**2) / 4
    assert (5 - Fraction(1, 2**22))**2 < power < 25
    assert 8 / math.sqrt(power) - 1 > 0.6
    assert Fraction(8 - 5, 5) == Fraction(3, 5)
    assert math.exp(-((0.6 - 0.595) / 0.595)**2) > 0.999


def test_flat_karp_flatt_diagnosis_requires_a_physical_fraction(tmp_path):
    for times, fraction in (
        ((12, 18, 20, 21), 2),
        ((12, 5, Fraction(8, 3), Fraction(3, 2)), Fraction(-1, 6)),
        ((12, 8, Fraction(20, 3), 6), Fraction(1, 3)),
        ((12, 6, 4, 3), 0),
        ((12, 12, 12, 12), 1),
    ):
        for p, elapsed in enumerate(times[1:], 2):
            effective = (p * Fraction(elapsed, times[0]) - 1) / (p - 1)
            assert effective == fraction
            assert (0 <= effective <= 1) == (Fraction(times[0], p) <= elapsed <= times[0])
    common = r"innerhalb der Messunsicherheit mit demselben seriellen Anteil $f_s\in[0,1]$"
    _check_algorithm_excerpts(tmp_path, 3, {
        28: (common, r"$\karpflatt(p)>1$", "von $2$ oder $-1/6$", "allein belegt die Ursache nicht"),
    })
    chapter = CANONICAL / "band2/ch22_speicher_parallel_performance.tex"
    diagnosis = chapter.read_text(encoding="ascii").split("Diagnosekraft von", 1)[1]
    assert common in diagnosis.split(r"\end{itemize}", 1)[0]


def test_mliqss_coupling_domain_matches_all_orders(tmp_path):
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.advanced_qss import mliqss1, mliqss2, mliqss3

    problem = InitialValueProblem(lambda t, y: (0.0, 0.0), 0, (1, 2), 0.25, autonomous=True)
    for solve in (mliqss1, mliqss2, mliqss3):
        trace = solve(problem, 1, simultaneous_tolerance=0.0, coupling_tolerance=0.0)
        assert trace.times[-1] == 0.25 and trace.states[-1] == (1, 2)
        for value in (-1.0, -math.inf, math.inf, math.nan, False):
            try:
                solve(problem, 1, simultaneous_tolerance=0.0, coupling_tolerance=value)
            except (TypeError, ValueError) as error:
                assert isinstance(error, TypeError if value is False else ValueError)
                assert "coupling_tolerance" in str(error)
            else:
                raise AssertionError((solve.__name__, value))
    _check_algorithm_excerpts(tmp_path, 2, {
        18: (
            r"endliche reelle Kopplungstoleranz $\mathrm{tol}_{\mathrm{cpl}}\ge0$ "
            "(Vorgabe im Rechenkern $10^{-12}$)",
            r"Kopplungstoleranz null", r'beide Eintr\"age von null verschieden',
            r"\abs{J_{ij}}>\mathrm{tol}_{\mathrm{cpl}} S_i",
            r"\abs{J_{ji}}>\mathrm{tol}_{\mathrm{cpl}} S_j",
            r"256\,\macheps\max(1,\max_{k,l}\abs{C_{kl}})",
        ),
    })


def test_c18_minimum_and_signal_checksum_with_synthetic_inputs():
    from argesim_benchmarks.models.c18_nonlinear_identification import C18DataSet, _data_evidence

    settings = dict(kind="synthetic", provenance="unit test", sampling_hz=2)
    try:
        C18DataSet((0, 1, 2, 3), (3, 2, 1, 0), **settings)
    except ValueError as exc:
        assert "length >= 5" in str(exc)
    else:
        raise AssertionError("Four pairs do not meet the signal length requirement")
    signals = C18DataSet((0, 1, 2, 3, 4), (4, 3, 2, 1, 0), **settings)
    serialized = (
        b'{"force":[4.0,3.0,2.0,1.0,0.0],"sampling_hz":2.0,'
        b'"thickening":[0.0,1.0,2.0,3.0,4.0]}'
    )
    evidence = _data_evidence(signals)
    assert evidence.signal_sha256 == hashlib.sha256(serialized).hexdigest()
    assert evidence.source_sha256 is None


def test_refinement_starting_values_and_stability_in_algorithm_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 1, {
        1: (
            "Schrittweitentripel",
            "das letzte erlaubte Tripel ohne Erfolg",
            "halbieren Sie $h$",
            "sofern eines verbleibt",
            "bleibt die Probe offen",
        ),
        2: (
            r'\abs{J_{11}}',
            r'Singul\"arwertzerlegung (SVD) von $J$',
            r'L\"osungsast',
            "numerischen Nullstellensucher",
            "erfolgloser Suche",
            "den kleinsten Wert aus einer numerischen",
            "zum Ast passenden Startwert",
            "Abbruchkriterien und Iterationsgrenze",
        ),
        9: (
            r'\algref{alg:I_3_brent}',
            r'g(t,\statevec{x})=x_i-c',
            r'\mathrm{maxiter}=100',
            r'\texttt{return\_bracket=True}',
            "keine spontane Resetkette",
            "gerundeten Klammermitte",
            r'\mathrm{tol}=\varepsilon_t',
            r'nach 100 Durchl\"aufen erfolglos',
            "Erst nach einem neuen akzeptierten Schritt",
        ),
        10: (
            r'\abs{\arg(-z)}\le\alpha_q',
            r'$86^\circ$, $73^\circ$, $51^\circ$, $17^\circ$',
            r'(\xi-1)^j\xi^{q-j}/j=z\xi^q',
            "auf seinem Rand muss einfach sein",
            "Warnschwelle $W>1$",
            "nach $N$ erfolglosen Versuchen",
            "halbiere den positiven Versuchsschritt",
            "Bei konstantem Schritt",
            "abgerundeten Halbwinkeln",
            r'Au{\ss}erhalb des Sektors',
            "im abgeschlossenen Einheitskreis",
            "kein kleinerer positiver Schritt darstellbar",
        ),
    })


def test_step_events_and_calendar_inputs_in_algorithm_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        11: (
            "nur die erste Komponente",
            r'Aufrufz\"ahler am Eintritt',
            r'Z\"ahlerstand null',
            "nach jedem Aufruf die Eingabe",
            r'getrennt f\"ur $\statevec{r}_1$ und $\statevec{r}_2$',
            r'St\"orfolge liegt au{\ss}erhalb',
            "$d+1$ Nullen",
            "Setze jeweils unmittelbar vor dem Aufruf $A=0$",
        ),
        12: (
            "ab seinem Eintritt",
            "ohne weitere Ablehnung",
            r'\texttt{ZeroDivisionError}',
            r'nach der ersten Fortschrittspr\"ufung',
            r'Zeiten $\tzero<\tend$',
            r'0<\hmin\le\hmax',
            r'einzigen neuen St\"utzpunkt',
            "verwirft die letzte Stufe vorsorglich",
            r'\texttt{rk23} z\"ahlt dann eine Ablehnung',
            r'\max(\hmin,\hstep/2)',
            "derselben Startsteigung",
            "reichen beide Kerne sofort weiter",
            r'Nur $\hmax$ darf $+\infty$ sein',
            "den Zustand nach dem Reset",
        ),
        15: (
            r'\texttt{solver\_defaults}',
            r'\texttt{solver\_options}',
            "an beiden Enden erneut",
            "ein positives Quantum",
            r'(3c_i-2a_i-b_i)\theta^2+(a_i+b_i-2c_i)\theta^3',
            "aufsteigender Potenzfolge",
            "nichtnegativer rationaler Makrozeit",
            r'au{\ss}erhalb der Nullstellensuche',
            r'haben je Schl\"ussel Vorrang',
            r'f_\sigma(t_R,\statevec{x}_R)',
            r'[a_i,\; 2(3c_i-2a_i-b_i),\; 3(a_i+b_i-2c_i)]',
            r'jedem eingetragenen Verfahren eine eigene Optionstabelle',
            r"\texttt{\{'rk45': \{'max\_step': 0.25\}\}}",
            r'W\"ahle die Tabelle zu $m$, auch wenn sie leer ist',
            r'zuerst \texttt{qss2}, dann \texttt{qss1}',
            r'\texttt{esdirk32}) nur \texttt{rk45}',
            r'Nimm den ersten vorhandenen Eintrag',
            r'Mische keine Verfahrenstabellen',
            r'bilden eine flache Tabelle und haben je Schl\"ussel Vorrang',
            r'\texttt{autonomous=True}',
            r'\texttt{interval\_tolerance} auf $10^{-14}$',
            r'dimensionslosen Koordinate $\theta$',
            r'H_{00}=(2v-3u)+1,\quad H_{10}=(v-2u)+\theta',
            r'H_{01}=-2v+3u,\quad H_{11}=v-u',
            r'Addiere von links nach rechts die vier Terme',
            r'H_{00}x_{L,i},\quad (H_{10}\Delta t)f_{L,i}',
            r'H_{01}x_{R,i},\quad (H_{11}\Delta t)f_{R,i}',
            r'\abs{g}>\varepsilon_g',
            "Fraction(str(",
            r'unbekannte Solveroptionen ergeben \texttt{TypeError}',
        ),
        19: (
            r'\texttt{sum(D) / len(D)}',
            "in Stichprobenfolge",
            r'Filtergrenze zu $+\infty$',
            "Setze dort $c=0$",
            r'lasse $h$ unver\"andert',
            r'ohne sofortiges Nachf\"ullen',
            "auf die neue Sprosse",
            r'Leere \texttt{Bottom}',
        ),
        20: (
            "optionale Endzeit $T$",
            r'$\macrot\le T$',
            "alle Mikroschritte",
            "durch $(T+1,0)$",
            r'Endzust\"ande aller LPs',
            "die vorderste Nachricht",
            r'hinten angef\"ugten Anti-Nachrichten',
            "positive ganze Zahl (Vorgabe $8$)",
            r'Ein Rollback vermindert den Z\"ahler nicht',
            r'deterministischen Ordnungspfad aus \algref{alg:II_10_pdes}',
            "mehrere Tripel enthalten",
            r'fr\"uhere Checkpoints bereits entfernt',
            r'Ohne gespeicherten Checkpoint entf\"allt',
            r'auch bei erneuter Ausf\"uhrung',
            r'nach dem vollen Ordnungsschl\"ussel sortierte',
            r'Schritt, auch bei erneuter Ausf\"uhrung nach einem Rollback',
        ),
    })


def test_event_budget_scaling_and_training_in_algorithm_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        25: (
            r'\textbf{Prozedur Ausf\"uhren} ($T,B$)',
            r'positives ganzzahliges Ereignislimit $B$. Setze $n\gets0$',
        ),
        28: (
            r'Der Messaufruf hat kein Argument f\"ur $p$',
            r'\texttt{work\_samples}',
            r'\texttt{parity\_reference\_sha256}',
            r'nach \texttt{repr} sortiert',
            r'direkt \texttt{value}',
            r'$0\le y\le x$',
            r'pL_p\le x+(p-1)y\le pU_p',
            "$L_p=U_p=T_p$",
            "Ein reines Amdahl-Modell passt nur",
            "positive Messgrenzen",
            r'einschlie{\ss}lich }1',
            "$y=f_s x$",
            "Zielwerte separat",
            r'Die Topologieangabe \texttt{workers}',
            r'\texttt{work} zeigt die letzte Messung',
            r'fehlendem Attributw\"orterbuch',
        ),
        29: (
            r'$1+\max(n_a,n_b-1)$',
            "$6-3-1-2E$",
            "$16/5/3$",
            "$18/6/2$",
            r'\texttt{random.Random(seed)}',
            r'\texttt{uniform(-0.5, 0.5)}',
            r'\texttt{uniform(-0.2, 0.2)}',
            r'Gau{\ss}-Jordan-Elimination',
            r'256\cdot 2^{-52}\max(1,\max_{ij}|A_{ij}|)',
            r'f\"unf Paaren f\"ur jede eigenst\"andige C18-Laborreihe',
            "$b_j=c=0$",
            r'den ersten betragsgr\"o{\ss}ten Eintrag',
            r'$A=L\transpose L+\lambda I$',
            "$N=30$",
        ),
        30: (
            "ID-Listen je Rolle direkt",
            "Zeilenfolge innerhalb jeder ID",
            r'Pr\"ufe dabei die Eingabehashes',
            "Modellaufbau samt Startwerten",
            "fortlaufenden Generator",
            "Gruppen von 16 Zeilen",
            "Adam-Schritt mit Lernrate $0{,}003$",
            r'$\tfrac12((y-\hat\mu)/\hat\sigma)^2+\log\hat\sigma$',
            "gesamten Auswahlvalidierung",
            "passende Anzahlen allein keine identische Zuordnung",
            r'die letzte gegebenenfalls k\"urzer',
            r'Vorw\"artsauswertung als Funktionen',
            "im Auswertungsmodus den MSE",
            r'bei \texttt{UQNO2d} mit $\hat\mu$',
        ),
    })


def test_fixed_step_bdf_angles_from_unit_circle():
    """Check the conservative wedges against the table and boundary locus."""
    from itertools import accumulate

    chapter, = (CANONICAL / "band1").glob("ch07_*.tex")
    reference = chapter.read_text(encoding="ascii")
    for order, sector in enumerate((86, 73, 51, 17), 3):
        # z(theta) = sum (1-exp(-i theta))^j/j. For stationary arguments
        # Im(conjugate(z) z') vanishes. Expand in cos(k theta) using T_k.
        coeff = [
            sum((60 // j) * (-1)**k * math.comb(j, k)
                for j in range(max(1, k), order + 1))
            for k in range(order + 1)
        ]
        terms = [[1] + [0] * order, [0, 1] + [0] * (order - 1)]
        for k in range(2, order + 1):
            terms.append(
                [-terms[-2][0]]
                + [2 * a - b for a, b in zip(terms[-1], terms[-2][1:])]
            )
        poly = [
            sum(k * a * b * terms[abs(k - j)][p]
                for k, a in enumerate(coeff) for j, b in enumerate(coeff))
            for p in range(order + 1)
        ]
        while len(poly) > 1 and sum(poly) == 0:
            poly = list(accumulate(poly))[:-1]  # remove the theta=0 root
        assert len(poly) in (2, 3)
        if len(poly) == 2:
            cosines = [-poly[0] / poly[1]]
        else:
            c, b, a = poly
            cosines = [(-b + s * math.sqrt(b*b - 4*a*c)) / (2*a) for s in (-1, 1)]
        angles = [90.0]  # limit at zero, opposite end at pi is positive real
        for x in cosines:
            d = 1 - complex(x, -math.sqrt(1 - x*x))
            z = sum(d**j / j for j in range(1, order + 1))
            angles.append(math.degrees(abs(cmath.phase(-z))))
        alpha = min(angles)
        assert sector <= alpha < sector + 1
        table = next(line for line in reference.splitlines()
                     if line.lstrip().startswith(f"{order} &") and r"A(\alpha)" in line)
        assert f"{alpha:.2f}".replace(".", "{,}") + r"^\circ" in table


def test_rhs_guard_and_adaptive_exception_boundaries():
    from unittest import TestCase

    from argesim_benchmarks.ivp import InitialValueProblem, IntegrationError
    from argesim_benchmarks.solvers.embedded23 import rk23
    from argesim_benchmarks.solvers.explicit import rk45

    def probe(error):
        calls = []

        def rhs(t, y):
            calls.append(t)
            if len(calls) == 2:
                raise error("stage probe")
            return (0.0, 0.0)

        return InitialValueProblem(rhs, 0.0, (1.0, 2.0), 1.0), calls

    problem, trace = probe(ValueError)
    for invalid in ((math.nan, 2.0), (1.0, math.nan), (0.0,) * 3):
        with TestCase().assertRaises(ValueError):
            problem.evaluate(0.0, invalid)
        assert not trace

    for error in (IntegrationError, OverflowError, ValueError, ZeroDivisionError):
        for kernel in (rk23, rk45):
            problem, trace = probe(error)
            if kernel is rk23 and error in (IntegrationError, OverflowError):
                run = kernel(problem, initial_step=1.0)
                assert run.times == (0.0, 0.5, 1.0)
                assert run.stats.rejected_steps == 1
                assert run.stats.rhs_evaluations == len(trace) == 8
                assert trace.count(0.0) == 1
            else:
                with TestCase().assertRaisesRegex(error, "stage probe"):
                    kernel(problem, initial_step=1.0)
                assert len(trace) == 2


def test_hybrid_endpoint_slopes_and_event_guards():
    """Only the Hermite branch can see both zeros of (t-1/4)(t-3/4)."""
    from unittest import TestCase

    from argesim_benchmarks import hybrid
    from argesim_benchmarks.runtime import _configured_options
    from nsa_devs.hypertime import HyperTime

    calls = []

    def slopes(t, y):
        calls.append((t, y))
        return (2 * t - 1,)

    def locate(guard, linear=False):
        event = hybrid.StateEvent("hit", guard, lambda t, y: y, "m", -1)
        mode = hybrid.HybridMode("m", slopes, (event,))
        return hybrid._step_event(
            mode, 0.0, x, 1.0, x, 1e-10,
            time_tolerance=1e-12, linear=linear, localize_events=True,
        )

    x = (3 / 16,)
    zero = hybrid.StateThreshold(0, 0.0)
    assert locate(zero, linear=True) == (None, 0)
    assert not calls
    hit, used = locate(zero)
    assert calls == [(0.0, x), (1.0, x)] and used == 2
    assert abs(hit[1] - 0.25) < 1e-12
    with TestCase().assertRaises(hybrid.IntegrationError):
        locate(lambda t, y: math.nan)
    assert HyperTime.at(0.1, 2).macro * 10 == 1
    assert _configured_options(
        "rk45", {"max_step": 0.25}, {"rk45": {"max_step": 2.0, "rtol": 1e-4}},
    ) == {"max_step": 0.25, "rtol": 1e-4}


def test_hybrid_step_caps_follow_method_defaults_and_call_options():
    """Both endpoint signs are positive unless the accepted step is short enough."""
    from argesim_benchmarks import hybrid

    def rhs(t, y):
        return (0.0,)

    event = hybrid.StateEvent(
        "fall", lambda t, y: (t - 0.125) * (t - 0.375), lambda t, y: y, "off", -1,
    )
    modes = {"on": hybrid.HybridMode("on", rhs, (event,)), "off": hybrid.HybridMode("off", rhs)}

    def events(defaults, method="rk45", **options):
        return hybrid.simulate_hybrid(
            modes, initial_mode="on", initial_state=(0.0,), t_bound=1.0, method=method,
            solver_defaults=defaults, solver_options={"initial_step": 1.0, **options},
        ).events

    cap = {"max_step": 0.25}
    nested = {"rk45": cap}
    assert not events(cap)  # No entry for the selected method.
    assert not events(nested, max_step=1.0)
    assert not events({**nested, "rk23": {}}, "rk23")
    for result in events(nested), events({}, max_step=0.25), events(nested, " RK23 "):
        hit, = result
        assert hit.target_mode == "off" and abs(float(hit.time.macro) - 0.125) < 1e-10
    assert nested == {"rk45": {"max_step": 0.25}}


def test_bqss_inherits_one_quantum_table_and_requires_autonomy():
    from unittest import TestCase

    from argesim_benchmarks import hybrid

    def advance(defaults, autonomous=True, **options):
        mode = hybrid.HybridMode("m", lambda t, y: (1.0,), autonomous=autonomous)
        return hybrid.simulate_hybrid(
            {"m": mode}, initial_mode="m", initial_state=(0.0,), t_bound=0.5,
            method=" BQSS ", solver_defaults=defaults, solver_options=options,
        ).times

    first = {"qss1": {"quantum": 0.125}}
    both = {**first, "qss2": {"quantum": 0.25}}
    assert advance(first) == (0.0, 0.125, 0.25, 0.375, 0.5)
    assert advance(both) == (0.0, 0.25, 0.5)
    assert advance(both, quantum=0.5) == (0.0, 0.5)
    for empty in "bqss1", "qss2":
        with TestCase().assertRaisesRegex(ValueError, "quantum"):
            advance({**both, empty: {}})
    with TestCase().assertRaisesRegex(ValueError, "autonomous"):
        advance(both, autonomous=False)


def test_hybrid_cubic_extremum_uses_unit_tolerance_and_hermite_basis():
    """The power form of 2*s**3 - s crosses the strict filter by one rounding."""
    from unittest.mock import patch

    from argesim_benchmarks import hybrid

    roots = hybrid._unit_interval_roots
    derivative = [-1.0, 0.0, 6.0]
    s, = roots(derivative, 1e-14)
    assert abs(s - 1 / math.sqrt(6)) < 1e-14
    level = -0.27216552687590867
    u, v = s**2, s**3
    basis = -(v - 2 * u + s) + (-2 * v + 3 * u) + (v - u) * 5
    power = 2 * v - s
    assert power - level < -1e-10 < basis - level < 0

    def locate(threshold):
        event = hybrid.StateEvent(
            "fall", hybrid.StateThreshold(0, threshold), lambda t, y: y, "m", -1,
        )
        mode = hybrid.HybridMode("m", lambda t, y: (6 * t**2 - 1,), (event,), autonomous=False)
        with patch.object(hybrid, "_unit_interval_roots", wraps=roots) as called:
            result = hybrid._step_event(
                mode, 0.0, (0.0,), 1.0, (1.0,), 1e-10,
                linear=False, time_tolerance=1e-10, localize_events=True,
            )
        called.assert_called_once_with(derivative, 1e-14)
        return result

    assert locate(level) == (None, 2)
    hit, used = locate(math.nextafter(level, math.inf))
    assert used == 2 and 0 < hit[1] < s


def test_hybrid_extrema_require_distinct_physical_times():
    from argesim_benchmarks import hybrid

    event = hybrid.StateEvent(
        "down", hybrid.StateThreshold(0), lambda t, y: y, "m", -1,
    )

    def locate(origin, span, left, right, a, b):
        mode = hybrid.HybridMode(
            "m", lambda t, y: (a if t == origin else b,), (event,), autonomous=False,
        )
        hit, used = hybrid._step_event(
            mode, origin, (left,), origin + span, (right,), 1e-10,
            localize_events=True, linear=False, time_tolerance=1e-15,
        )
        assert used == 2
        return hit

    # The first maximum is near 5e-15. It coincides with the left endpoint
    # at t=1000, where even the next representable sample is negative.
    args = (1.0, -5e-11, -1.0, 1e15, 1e29)
    assert locate(1000.0, *args) is None
    hit = locate(0.0, *args)
    assert 5e-15 < hit[1] < 2e-14

    # The minimum of (t - 3/8)**2 - r**2 maps to an interior time, but
    # neither physical sample at 1/4 or 1/2 reaches the smaller radius.
    origin = float(2**50)
    assert math.ulp(origin) == 0.25
    for radius in (1 / 16, 3 / 16):
        value = (3 / 8)**2 - radius**2
        hit = locate(origin, 0.75, value, value, -0.75, 0.75)
        if radius == 1 / 16:
            assert hit is None
        else:
            assert hit[1] == origin + 0.25 and hit[4] == "time_resolution"
            assert hit[3].left == origin and hit[3].right == hit[1]
            assert hit[3].left_value > 0 > hit[3].right_value == hit[2][0]


def test_hybrid_callback_uses_the_same_probe_state_as_brent():
    from argesim_benchmarks import hybrid

    origin = float(2**50)
    samples = []

    def guard(t, y):
        samples.append((t - origin, y[0]))
        return y[0] * (y[0] - 0.45)

    event = hybrid.StateEvent(
        "return", guard, lambda t, y: hybrid.HybridReset(y, terminate=True), "m", 1,
    )
    result = hybrid.simulate_hybrid(
        {"m": hybrid.HybridMode("m", lambda t, y: (1.0,), (event,))},
        initial_mode="m", initial_state=(0.0,), t0=origin, t_bound=origin + 0.75,
        method="euler", solver_options={"step": 0.75},
    )
    # A half-step probe rounds to 0.5, where the guard is positive.
    # A quarter-step probe rounds to 0.25 and supplies the negative side.
    assert all(abs(offset - state) < 1e-15 for offset, state in samples)
    hit, = result.events
    assert hit.localization_diagnosis == "time_resolution"
    bracket = hit.time_bracket
    assert bracket.left == origin + 0.25 and bracket.right == origin + 0.5
    assert bracket.left_value < 0 < bracket.right_value
    assert result.final_time == bracket.right and result.final_state == (0.5,)


def test_hybrid_ball_table_uses_one_contact_trace():
    from unittest.mock import patch

    from argesim_benchmarks import hybrid

    chapter = CANONICAL / "band2/ch15_ereignislokalisierung_hybrid.tex"
    text = chapter.read_text(encoding="ascii")
    example = text.split("Brent-ULP-Schutz und hybrider Dimensionswechsel am springenden Ball.}\n")[1]
    code = example.split(r"\end{argesimlisting}", 1)[0]
    # Only execute the inspected verification listing, with its published defaults.
    if hashlib.sha256(code.encode("ascii")).hexdigest() != (
        "91a7ed377eff786f4888f03cef49732cbbe23638f2f6f81f87e0b35b715a5b3e"
    ):
        raise AssertionError("Review the changed bouncing-ball listing and its reference run")
    trace = []
    simulate = hybrid.simulate_hybrid

    def observe(*args, **kwargs):
        result = simulate(*args, **kwargs)
        trace.append(result.events)
        return result

    with patch.object(hybrid, "simulate_hybrid", observe):
        exec(compile(code, str(chapter), "exec"), {"__name__": "__main__"})
    events, = trace
    assert len(events) == 56 and events[-1].target_mode == "rest"
    for first, second in zip(events, events[1:]):
        dt = float(second.time.macro) - float(first.time.macro)
        assert dt > 0 and first.state_after == (0.0, -0.85 * first.state_before[1])
        assert abs(second.state_before[1] - first.state_after[1] + 9.81 * dt) < 1e-12

    # Unrounded values from one CPython 3.12.12 run. Other summation orders
    # can change the final digits, so bound the live run separately.
    recorded = {
        1: (0.638550856814101, -6.264183905346332),
        2: (1.7240873133980728, -5.324556319544383),
        3: (2.646793301421731, -4.525872870899361),
        56: (7.874510854850376, None),
    }
    table = text.split(r"\label{tab:II_5_experiment}", 1)[1].split(r"\end{table}", 1)[0]
    note = text.split(r"\label{tab:II_5_experiment}", 1)[1].split(r"\end{table}", 1)[1].strip().splitlines()[0]
    assert "CPython~3.12.12" in note and "neun Nachkommastellen" in note
    rows = [line.replace("{,}", ".").split("&") for line in table.splitlines()
            if line.strip().startswith("$") and "&" in line]
    assert [row[0].strip().strip("$") for row in rows] == list(map(str, recorded))
    pairs = []
    for (k, (time, velocity)), row in zip(recorded.items(), rows):
        assert row[2].strip() == f"${time:.9f}$"
        assert abs(float(events[k - 1].time.macro) - time) < 1e-8
        if velocity is None:
            assert row[4].strip() == "---"
            continue
        assert row[4].strip() == f"${velocity:.9f}$"
        assert abs(events[k - 1].state_before[1] - velocity) < 1e-8
        pairs.append(tuple(Fraction(row[i].strip().strip("$")) for i in (2, 4)))
    g, e = Fraction("9.81"), Fraction("0.85")
    budget = (1 + e + 2 * g) * Fraction("0.5e-9")
    for (t1, v1), (t2, v2) in zip(pairs, pairs[1:]):
        assert abs(v2 + e * v1 + g * (t2 - t1)) <= budget


def test_hybrid_tolerance_band_is_closed_at_interior_extrema():
    """One RK4 step exactly reproduces the endpoints of x = (t - 1/2)**2."""
    from argesim_benchmarks import hybrid

    def rhs(t, y):
        return (2 * t - 1,)

    tol = 1e-10

    def events(level):
        event = hybrid.StateEvent(
            "down", hybrid.StateThreshold(0, level), lambda t, y: y, "off", -1,
        )
        modes = {
            "on": hybrid.HybridMode("on", rhs, (event,), autonomous=False),
            "off": hybrid.HybridMode("off", rhs, autonomous=False),
        }
        run = hybrid.simulate_hybrid(
            modes, initial_mode="on", initial_state=(0.25,), t_bound=1.0, method="rk4",
            solver_options={"step": 1.0}, event_tolerance=tol, event_time_tolerance=1e-13,
        )
        if not run.events:
            assert run.times == (0.0, 1.0) and run.final_state == (0.25,)
        return run.events

    # At t=1/2 the exact guard is -level. Even equality on either side is discarded.
    inside = math.nextafter(tol, 0.0)
    outside = math.nextafter(tol, math.inf)
    for level in (-outside, -tol, -inside, -(2**-34), 0.0, inside, tol):
        assert not events(level)
    hit, = events(outside)
    assert hit.target_mode == "off"
    assert abs(float(hit.time.macro) - (0.5 - math.sqrt(outside))) < 1e-11


def test_hybrid_ball_text_and_algorithm_apply_the_same_strict_filter():
    chapter = CANONICAL / "band2/ch15_ereignislokalisierung_hybrid.tex"
    text = chapter.read_text(encoding="ascii")
    example = text.split(r"\label{subsec:II_5_isolierung}", 1)[1].split(r"\end{enumerate}", 1)[0]
    rule = text.split(r"\label{alg:II_5_simulate_hybrid}", 1)[1].split(r"\end{algorithmus}", 1)[0]
    assert r"nur Stellen mit $\abs{p_i(\theta)-L}>\varepsilon_{\mathrm{tol}}$" in example
    assert r"im Toleranzband oder auf dessen Rand entf\"allt" in example
    assert r"Behalte nur Stellen mit $\abs{g}>\varepsilon_g$" in rule


def test_hybrid_ball_uses_computed_apex_at_the_strict_guard_boundary():
    """A single RK4 step spans liftoff and return, with an initially inactive guard."""
    from argesim_benchmarks import hybrid

    def flight(t, state):
        return (state[1], -2.0)

    event = hybrid.StateEvent(
        "ground", hybrid.StateThreshold(0, 0.0), lambda t, y: y, "off", -1,
    )
    modes = {"on": hybrid.HybridMode("on", flight, (event,)), "off": hybrid.HybridMode("off", flight)}

    def solve(name="on", **options):
        return hybrid.simulate_hybrid(
            modes, initial_mode=name, initial_state=(0.0, 1.0), t_bound=1.25,
            method="rk4", solver_options={"step": 1.25}, **options,
        )

    # Read the accepted endpoint without an event. RK4 sums can round differently.
    right = solve("off").final_state
    assert right[0] == -0.3125
    velocity = 1.0 + 1.25 * sum((-1 / 3, -2 / 3, -2 / 3, -1 / 3))
    assert right[1] == velocity
    a, b = 1.25, 1.25 * velocity
    s, = hybrid._unit_interval_roots(
        [a, 2 * (3 * right[0] - 2 * a - b), 3 * (a + b - 2 * right[0])], 1e-14,
    )
    assert abs(s - 0.4) < 1e-14
    u, v = s**2, s**3
    apex = (v - 2 * u + s) * 1.25 + (-2 * v + 3 * u) * right[0]
    apex += ((v - u) * 1.25) * velocity
    assert abs(apex - 0.25) <= math.ulp(0.25)
    for tol in (apex, math.nextafter(apex, math.inf)):
        assert not solve(event_tolerance=tol).events
    for run in solve(), solve(event_tolerance=math.nextafter(apex, 0.0)):
        hit, = run.events
        assert hit.target_mode == "off" and abs(float(hit.time.macro) - 1.0) < 1e-9

    # Hold the exact endpoint fixed to isolate the two sub-quarter tolerances.
    def fixed(tol):
        hit, _ = hybrid._step_event(
            modes["on"], 0.0, (0.0, 1.0), 1.25, (-0.3125, -1.5), tol,
            time_tolerance=1e-10, linear=False, localize_events=True,
        )
        return hit

    assert fixed(0.24999999999999997) is None
    assert fixed(0.24999999999999994) is None
    assert abs(fixed(0.24999999999999992)[1] - 1.0) < 1e-9


def test_hybrid_ball_retention_claim_distinguishes_geometry_from_roundoff():
    chapter = CANONICAL / "band2/ch15_ereignislokalisierung_hybrid.tex"
    text = chapter.read_text(encoding="ascii")
    example = text.split(r"\label{subsec:II_5_isolierung}", 1)[1].split(r"\end{enumerate}", 1)[0]
    assert r"Scheitel der exakten Flugbahn" in example
    assert r"in Binary64 berechnete W\"achterwert" in example
    assert r"Standardtoleranz $\varepsilon_{\mathrm{tol}}=10^{-10}\unit{m}$ bleibt der Teilpunkt" in example
    assert r"\varepsilon_{\mathrm{tol}}<0{,}25" not in example


def test_calendar_mean_overflow_and_ladder_insertion():
    """An overflowing sum and an immediate refill both affect the algorithm."""
    from statistics import mean

    from nsa_devs.calendars import CalendarQueue, LadderQueue
    from nsa_devs.hypertime import HyperTime

    # These two rounded adjacent gaps sum to the overflow midpoint.
    end = float.fromhex("0x1.fffffffffffffp+1023")
    middle = float(3 << 970)
    gaps = [middle, end - middle]
    assert math.isinf(sum(gaps)) and mean(gaps) == 2**1023
    calendar = CalendarQueue(initial_width=4.0)
    assert calendar._estimate_width([0.0, middle, end]) == 1.0
    assert calendar._estimate_width([0.0, end]) == end

    queue = LadderQueue(threshold=2, max_rungs=2, max_buckets=4)
    for t in (0, 20, 40, 60):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.pop().time == HyperTime.at(0)
    start = queue._top_start
    for t in (3, 1, 2):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert len(queue._bottom) == 3 and len(queue._rungs) == 1
    queue.push(HyperTime.at(4), "4", lambda: None)
    assert not queue._bottom and queue._top_start == start
    assert [rung.cur_bucket for rung in queue._rungs] == [1, 0]
    assert sum(map(len, queue._rungs[-1].buckets)) == 4
    assert [queue.pop().time.macro for _ in range(7)] == [1, 2, 3, 4, 20, 40, 60]
    assert queue.pop() is None


def test_pdes_inclusive_horizon_keeps_indices_and_microsteps():
    """Filtering leaves gaps in the initial and emitted causal indices."""
    from fractions import Fraction

    from nsa_devs.hypertime import HyperTime
    from nsa_devs.pdes import (
        ConservativePdesEngine, InitialPdesEvent, LogicalProcessSpec, PdesModel,
        TimeWarpPdesEngine,
    )

    end = Fraction(1, 3)
    current = HyperTime(end, 2)
    later = HyperTime(end + Fraction(1, 7), 0)

    def send(state, time, payload, sender):
        return state + (payload,), [
            (1, later, "excluded"),
            (1, time, "same", -3),
            (1, HyperTime(end, 3), "micro"),
        ]

    def receive(state, time, payload, sender):
        return state + (payload,), []

    model = PdesModel(
        (LogicalProcessSpec(0, (), send, out_neighbors=(1,)),
         LogicalProcessSpec(1, (), receive)),
        (InitialPdesEvent(1, later, "beyond"), InitialPdesEvent(0, current, "root", 5)),
    )
    cmb = ConservativePdesEngine(model).run(until=end)
    assert [r.causal_id for r in cmb.trace] == [(1,), (1, 1), (1, 2)]
    assert [r.time.micro for r in cmb.trace] == [2, 2, 3]
    assert cmb.final_states == {0: ("root",), 1: ("same", "micro")}
    for every in (1, 2, 8):
        result = TimeWarpPdesEngine(model, gvt_interval=every).run(until=end)
        assert result.trace == cmb.trace and result.final_states == cmb.final_states
        assert result.telemetry.gvt_computations == 3 // every + 1


def test_scaling_parity_uses_the_converted_result():
    """Keep the internal fingerprint separate from a tolerance comparison."""
    from dataclasses import dataclass
    from enum import Enum

    from argesim_benchmarks.performance import _fingerprint
    from argesim_benchmarks.runner import to_jsonable

    class Mode(Enum):
        EXACT = "exact"

    @dataclass
    class Row:
        mode: Mode
        data: tuple

    row = Row(Mode.EXACT, ({2, 10}, {7: "\u03bc"}, -0.0))
    assert to_jsonable(row) == {"mode": "exact", "data": [[10, 2], {"7": "\u03bc"}, -0.0]}
    expected = br'{"data":[[10,2],{"7":"\u03bc"},-0.0],"mode":"exact"}'
    assert _fingerprint(row) == hashlib.sha256(expected).hexdigest()


def test_chronological_embargo_must_leave_whole_two_lag_windows():
    from unittest import TestCase

    from argesim_benchmarks.solvers.sciml.diagnostics import ChronologicalGroupSplit

    with TestCase().assertRaises(ValueError):
        ChronologicalGroupSplit(embargo=1).split(6)
    splitter = ChronologicalGroupSplit(embargo=2)
    for count, lengths in [(18, (10, 3, 1)), (28, (16, 5, 3)), (30, (18, 6, 2))]:
        parts = splitter.split(count)
        assert tuple(map(len, parts)) == lengths
        assert all(len(part[2:]) > 0 for part in parts) == (count == 28)


def test_damped_solver_pivot_floor_uses_the_original_matrix():
    from unittest import TestCase

    from argesim_benchmarks.ivp import IntegrationError
    from argesim_benchmarks.solvers._polynomial import solve_linear_system

    for k in (0.5, 1.0, 4.0):
        floor = 256 * 2.0**-52 * max(1.0, k)
        with TestCase().assertRaises(IntegrationError):
            solve_linear_system([[0, floor], [k, 0]], [floor, k])
        usable = math.nextafter(floor, math.inf)
        assert solve_linear_system([[0, usable], [k, 0]], [usable, k]) == [1, 1]


def test_diffusion_group_membership_and_order_are_distinct():
    import numpy as np

    from argesim_benchmarks.experiments.sciml_operator_study import split_train_select_cal_test

    ids = list(range(136)) + [2, 0, 2]
    fields = np.arange(len(ids), dtype=np.float32)[:, None]
    parts = split_train_select_cal_test(ids, fields)
    by_id = [list(dict.fromkeys(ids[i] for i in rows)) for rows in parts]
    assert list(map(len, by_id)) == [75, 19, 19, 23]
    assert sorted(k for group in by_id for k in group) == list(range(136))
    for group, rows in zip(by_id, parts):
        assert rows.tolist() == [i for k in group for i, key in enumerate(ids) if k == key]
    changed = split_train_select_cal_test(ids, fields, seed=2028)
    other = [[ids[i] for i in rows] for rows in changed]
    assert [len(set(v)) for v in other] == [75, 19, 19, 23]
    assert any(set(a) != set(b) for a, b in zip(by_id, other))


def test_stage_times_and_stability_in_algorithm_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 1, {
        1: (
            "geschlossenen Intervalls",
            "sofort als offen",
            r'auch wenn weitere Tripel erlaubt w\"aren',
            r'Nur bei g\"ultiger Sch\"atzung oberhalb',
            "$K$ von Verfeinerungen",
            r'$K+1$ L\"aufe',
            "erneut durch zehn",
            "nicht mehr kleiner darstellbar",
        ),
        4: (
            "$d=rm$",
            r'y_\ell=q^{(\ell-1)}',
            r'Zeitargument $t_\ast$',
            r'skalare Koordinate $j=1,\dots,d$',
        ),
        5: (
            "$c_1=0$ jeweils exakt",
            r'Vergleiche f\"ur $i=2,\dots,s$',
            "vor dem Feldaufruf $t_i$",
            r'sofort auch jede Komponente von $\statevec{k}_i$',
        ),
        6: (
            r'$t_+=\tend$',
            "$c_i=1$ genau $t_+$",
            r'$(3/4)\hstep$',
            r'$t \leftarrow t_+$',
            r'$H=t-t_{\mathrm{alt}}$',
            r'$\theta=(\tau-t_{\mathrm{alt}})/H',
        ),
        7: (
            "$t_3=t_4=t_+$",
            r'\statevec{f}(t_i,Y)',
            r'\statevec{k}_i=\statevec{f}(t_i,\statevec{Y}_i)',
            "akzeptiere $t_+$",
            r'$K_{\max}$ Newton-Durchl\"aufe',
            r'Nachpr\"ufung an $Z$',
        ),
        10: (
            r'$\sum_{j=1}^q 1/j-z$',
            "Schur-Rekursion",
            r'$\abs{D}\le 2^{-40}S$',
            r'b_{k-1}=\overline{a_n}a_k-a_0\overline{a_{n-k}}',
            "$n=1$ und $D=0$",
            "Vielfachheiten der Randwurzeln",
            r'$\operatorname{Re}\lambda\le0$',
            "rein imagin",
            "Ist sie leer",
            "jede Mode dieser Menge",
        ),
    })


def test_startup_events_and_rollback_in_algorithm_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 2, {
        11: (
            r'k_4&=f(t+\hstep,y+\hstep k_3)',
            r'y\gets y+\hstep(k_1+2k_2+2k_3+k_4)/6',
            "absolute Rundungsreserve",
            "Vorgabe dieses Binary64-Tests",
            "positive ganze Zahlen $d,M$",
            "eine nichtendliche Zeit",
            "falschen Ausgabel",
            r'\texttt{IntegrationError}',
            "Vertragsausnahme je Probe",
        ),
        12: (
            r'Erh\"ohe in beiden F\"allen $n_{\mathrm{acc}}$ einmal',
            r'\statevec{k}^-=\statevec{f}(t_*,\statevec{y}^-)',
            "lasse den Puffer leer",
            r'Budget- und Fortschrittspr\"ufung',
            r'$t_i=t_+$ f\"ur jedes $c_i=1$',
            r'$t_+=\tend$ bei $\hstep=R$',
            r'\glref{eq:II_2_tableau_bs32}',
            r'\glref{eq:II_2_tableau_dp54}',
            "strikt untere Dreiecksmatrix",
            "wiederhole einen Skalar",
            r'\frac{5179}{57600}',
            "7/24 & 1/4 & 1/3 & 1/8",
        ),
        15: (
            "Suche auf dem Einheitsintervall",
            r'r-l\le\min(10^{-14},10^{-8}m)',
            "$m$ mit einem Rand",
            r'16\cdot 2^{-52}',
            r'Eine Doppelwurzel z\"ahlt einmal',
            r'\texttt{eqss}$j$ f\"ur \texttt{eliqss}$j$',
            r'\texttt{liqss-bdf} verwendet $L\cup R$',
            r'\texttt{euler}',
            r'\texttt{relative\_quantum}',
            r'\texttt{max\_coupling\_iterations}',
        ),
        17: (
            r'exakte Kontaktpr\"ufung in Phase~1',
            "Gleitkomma-Uhr ab null",
            r'|c-h|\le\varepsilon_t\max(1,|t|,|h|)',
            r'|c-h|\,|v|\le\min(10^{-8}\Delta,8\max(U(x),U(\Delta)))',
            "8U_*,2U(t)|v|",
            r'U_*=\max(U(x),U(q),U(\Delta))',
            "vorgegebene Binary64-Routine",
            r'Komponenten von $\statevec{q}(j\delta)$ direkt',
            r'urspr\"unglichen algebraischen Knoten',
            r'ohne sie nochmals zu \"andern',
            "$p+1$ Aufrufe der Koeffizientenroutine",
        ),
        18: (
            "Tripel $(a,u_0,u_1)$ komponentenweise als rationale Zahlen",
            "$r_k=a q_k+1$ und dann $u_k=r_k-aq_k$",
            "$((a^2 q_0)+u_1)+a u_0$",
            "$(a^2 q_1)+a u_1$",
            "Nullstelle $39/49$",
            r'auch bei unver\"anderter Meldung',
            r'f\"ur jeden f\"alligen oder durch ein Paar gebundenen Index',
            r'mit den verschobenen alten \"ubereinstimmen',
        ),
        20: (
            "Makroanteil null",
            r'\ell_v\gets\min(\ell_v,\ell_w)',
            r'\ell_v\gets\min(\ell_v,d_w)',
            "Ab zwei Knoten",
            "eine deklarierte Kante",
            r'auch Eintr\"age nach $T$',
            "erst danach den Endzeitfilter",
            "gemeinsame FIFO-Schlange",
            "direkt an der Zustellfunktion",
            "zuerst die Anti-Nachricht",
            "in die Eingangsqueue gelangt",
        ),
    })


def test_comparison_and_deployment_rules_in_algorithm_excerpts(tmp_path):
    _check_algorithm_excerpts(tmp_path, 3, {
        23: (
            r'endliches $T_{\max}>0$',
            r'$m\ge1$ Eintr',
            "nicht endlichem Kandidatenwert",
            "vor der Maximumsbildung jeden Nenner",
            "Jede feste Konfiguration",
            r'h\"ochstens einen Eintrag',
            r'fehlenden Paaren $r_{p,s}=\infty$',
            "Nenner des Profils bleibt",
        ),
        24: (
            r't \leftarrow T_k',
            "gleichzeitigen, unbeteiligten Paares",
        ),
        25: (
            r'$(k T_{\text{ab}}, 0)$',
            'einer eigenen Integratorzeit $t_x=0$',
            'nur bei positiver Restzeit von $t_x$ bis zum Termin',
            'am letzten verarbeiteten Abtasttermin',
            'Ohne neue Probe bleibt sein Eingangsstand erhalten',
            r'Nur bei $t_x<T=t_{\text{end}}$ integriert der Aufrufer',
            r'gehaltenen Stellgr\"o{\ss}e genau einmal von $t_x$ bis $T$',
            'speichert Zustand und $t_x=T$',
            r'Ereignisuhr, Warteschlange und Z\"ahler bleiben dabei unver\"andert',
            r'bei Fortsetzung $T\ge t_x$',
            r'endliche reelle Priorit\"aten $p_e$',
            "vor dem ersten Aufruf",
            "auch zwischen zwei Aufrufen",
            "Addiere die Periode nicht wiederholt",
            "gerundete Produkt als Termin",
            "Gitterregel hat Vorrang",
        ),
        26: (
            r'45\,021{,}6231\,\unit{mg/m^3}',
            "genau eine Quellverteilung",
            r'stets $N_y\ge 3$',
            "$(q/4,q/2,q/4)$",
            r'\sum_{i,j}Q_{ij}=\dot m',
            "$D_x=D_y=D=0{,}0432$",
            r'$\lambda=\lambda_{\max}=0$',
            "$(x_0,y_0)=(0,0)$",
            "(5-v_x a)^2",
            "$N_x=129$",
        ),
        27: (
            '(0.1719,-0.38289)',
            "65(i+1/2)/257-1/2",
            r'24\times132\,098',
            r'x=(p,p^2,\ln(1+nU_0/256),d,pd)',
            r'(1,z,\tanh(zW+b))',
            r'148\times24',
            "n=K_1+4j",
            "n=K_2-128+4j",
            r'85\,000',
            "0.9063,-0.51500",
            "Endfensterdiagnose",
            "(i+c_y,j+c_x)",
            r'endliches $\tau>1/2$',
            "auch unten, links und rechts",
            r'nicht positivem $\rho$',
            "Links ohne Ziel",
        ),
        28: (
            r'unter \texttt{topology}',
            r'\texttt{accepted\_steps}',
            r'\texttt{rejected\_steps}',
            r'\texttt{rhs\_evaluations}',
            "anstelle der gesamten Liste",
            "ohne weiteren Aufruf",
            "bereits umgewandelten Elements",
            r'verschiedene Schl\"ussel dieselbe Zeichenkette',
            "obliegt dem Aufrufer",
        ),
        29: (
            "t_n=n/f_s",
            "freiem Achsenabschnitt",
            "Krafteinheiten pro Sekunde",
            "erweiterten Matrix durch ihre euklidische Norm",
            r'durch die zugeh\"orige Spaltennorm',
            "gesamte Suche mit Fehler",
            "nur die Anpassung dieses Seeds",
        ),
        30: (
            r'$0{,}003\,\frac{m_j/(1-\beta_1^j)}',
            r'(\beta_1,\beta_2)=(0{,}9,0{,}999)',
            r'\sqrt{v_j/(1-\beta_2^j)}+10^{-8}',
            r'\operatorname{softplus}(a)+10^{-4}',
            "linearen Zweig",
            "Der Trainingsverlust verwendet",
            r'torch.manual\_seed(seed)',
            r'torch.Generator().manual\_seed(seed)',
            "torch.randperm(n, generator=g)",
            "PyTorch~2.8.0 auf der CPU",
        ),
        31: (
            r'm=\lfloor W/2\rfloor+1',
            r'\texttt{RuntimeError} und \texttt{ValueError}',
            "gesamte Teilausgabe",
            "exakt die aufgerufene Zeilenzahl",
            "eine einzige Basiszeile",
        ),
        32: (
            r'$G\ge1$',
            r'$b_t\ge0$',
            r'R_k=\sum_{\ell=0}^4 (h_k\mat{A})^\ell/\ell!',
            r'\exp(h_kM_k)',
            r'\max_{0\le i<j\le N}\lVert R_{j-1}\cdots R_i\rVert_2\le G',
            r'\rVert_2\le b_t',
            "Routine mit Fehlerkontrolle",
        ),
        33: (
            "erst nach der Korrektur $u_k$",
            "Ohne zweites Argument bleibt der Speicher",
            "Zeile $j$ von $X$",
            "$k+j+1$",
            "Der Anfangszustand ist keine Zeile",
            "falsche Form oder ein nichtendlicher Eintrag",
            "wirklich angelegten Stellwert",
            r'$Q_w=Q_{\mathrm{aug}}$',
            "$S$ eine erfolgreiche Cholesky-Zerlegung",
            "Symmetrisiere auch $P^+$",
            r'$L=A_a\lim_k K_k$',
            r'$SK\transpose=C_a P^-$',
        ),
        34: (
            "Die Schritte 4 bis 6",
            "dieselbe Kosteneinheit und Systemgrenze",
            r'ganze Anfragen $m\ge1$',
            "fallweise Referenzwerte",
            "Zeitreihen der Kovarianzen",
            "den Kranlauf",
            r'Faktor $\rho_a>1$',
            r'$h_a/\rho_a$',
            r'\abs{Q_j^{(\ell+1)}-Q_j^{(\ell)}}\le b_{j,a}',
            r'Abweichungsnorm h\"ochstens $\delta_l$',
            "die Zahl der Verfeinerungen",
        ),
    })
    spec = tmp_path / "ch26_waermeleitung_diffusion_c19r" / "algorithm_spec.md"
    excerpt = " ".join(spec.read_text(encoding="ascii").split())
    reference = r"$45\,021{,}6231\,\unit{mg/m^3}$."
    outflow = r'Setze f\"ur die ausgetretene Masse'
    comparison = (
        "Berichte die Differenz des Zellmittels bei $(5,0)$ zum Punktwert. "
        r'F\"ur diesen Vergleich auf endlichem Gebiet gilt keine feste Fehlerschranke.'
    )
    assert excerpt.count(reference) == excerpt.count(outflow) == 1
    assert f"{reference} {comparison} {outflow}" in excerpt


def test_c09_continuous_state_between_samples_and_on_resumption():
    """For unit gain and period, x' = -x - x_k until the next sample."""
    time, state, held, pending = Fraction(0), 1.0, None, 0
    intervals = []

    def advance(stop):
        nonlocal time, state
        assert time <= stop
        if time < stop:
            intervals.append((time, stop))
            state = (state - held) * math.exp(float(time - stop)) + held
            time = stop

    def execute(horizon):
        nonlocal pending, held
        assert time <= horizon
        count = 0
        while pending <= horizon:
            advance(Fraction(pending))
            held = -state
            pending += 1
            count += 1
        return count, pending, time, state

    factor = 2 * math.exp(-1) - 1
    assert execute(1) == (2, 2, 1, factor)
    assert execute(Fraction(3, 2)) == (0, 2, 1, factor)
    advance(Fraction(3, 2))  # The caller requests the intermediate value.
    halfway = factor * (2 * math.exp(-0.5) - 1)
    assert math.isclose(state, halfway, rel_tol=0, abs_tol=1e-15)
    snapshot = state
    assert execute(Fraction(3, 2)) == (0, 2, Fraction(3, 2), snapshot)
    count, following, stamp, result = execute(2)
    assert (count, following, stamp) == (1, 3, 2)
    assert math.isclose(result, factor**2, rel_tol=0, abs_tol=1e-15)
    assert intervals == [(0, 1), (1, Fraction(3, 2)), (Fraction(3, 2), 2)]


def test_fixed_steps_use_the_prescribed_final_time():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.explicit import euler, rk4

    for start, bound in ((-1.0, 0.1), (-1.0, 0.2), (-2.0**53, 1.0)):
        width = bound - start
        assert start + width != bound
        for method in (euler, rk4):
            times = []

            def constant(t, y):
                times.append(t)
                return (1.0,)

            problem = InitialValueProblem(constant, start, (0.0,), bound)
            run = method(problem, width, max_steps=1)
            assert run.times == (start, bound)
            assert math.isclose(run.states[-1][0], width, rel_tol=1e-15)
            half = start + width / 2
            assert times == ([start] if method is euler else [start, half, half, bound])
            assert run.stats.rhs_evaluations == len(times)


def test_all_unit_abscissae_see_the_recorded_adaptive_endpoint():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.embedded23 import esdirk32, rk23
    from argesim_benchmarks.solvers.explicit import rk45

    for method, count in ((rk23, 1), (rk45, 2), (esdirk32, 2)):
        options = {"jacobian": lambda t, y: ((0.0,),)} if method is esdirk32 else {}
        for start, bound in ((-1.0, 0.1), (-1.0, 0.2), (-2.0**53, 1.0)):
            calls = []

            def rate(t, y):
                assert start <= t <= bound
                calls.append(t)
                return (0.0,)

            problem = InitialValueProblem(rate, start, (1.0,), bound)
            run = method(problem, initial_step=bound - start, max_steps=1, **options)
            assert run.times == (start, bound) and run.states == ((1.0,), (1.0,))
            assert calls[-count:] == [bound] * count and calls.count(bound) == count
            assert run.stats.rhs_evaluations == len(calls)


def test_rejected_endpoint_trials_keep_the_old_time_and_derivative():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.embedded23 import esdirk32, rk23
    from argesim_benchmarks.solvers.explicit import rk45

    for method in (rk23, rk45, esdirk32):
        calls = []

        def exponential(t, y):
            calls.append(t)
            assert -1.0 <= t <= 0.1
            return y

        options = {"jacobian": lambda t, y: ((1.0,),)} if method is esdirk32 else {}
        problem = InitialValueProblem(exponential, -1.0, (1.0,), 0.1)
        run = method(problem, initial_step=1.1, **options)
        assert run.stats.rejected_steps > 0 and run.times[1] < run.times[-1] == 0.1
        assert calls.count(-1.0) == 1 and calls[-1] == 0.1
        assert calls.index(0.1) < calls.index(run.times[1])
        assert run.stats.rhs_evaluations == len(calls)
        assert abs(run.states[-1][0] - math.exp(1.1)) < 2e-5


def test_finite_runge_kutta_stage_times_with_large_numerators():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.embedded23 import rk23
    from argesim_benchmarks.solvers.explicit import rk45

    for h in (0.1, 0.7, 1e308):
        def offset(i, j):
            return i*h/j if math.isfinite(i*h) else (i/j)*h

        for method, stages in (
            (rk23, [0.0, h/2, offset(3, 4), h]),
            (rk45, [0.0, h/5, offset(3, 10), offset(4, 5), offset(8, 9), h, h]),
        ):
            seen = []

            def zero(t, y):
                seen.append(t)
                return (0.0,)

            problem = InitialValueProblem(zero, 0.0, (1.0,), h)
            run = method(problem, initial_step=h, max_steps=1)
            assert run.times == (0.0, h) and seen == stages
            assert all(math.isfinite(t) and 0 <= t <= h for t in seen)


def test_regular_progress_and_stalled_clocks_are_distinct():
    from unittest import TestCase

    from argesim_benchmarks.ivp import InitialValueProblem, IntegrationError
    from argesim_benchmarks.solvers.embedded23 import esdirk32, rk23
    from argesim_benchmarks.solvers.explicit import euler, rk4, rk45

    for method in (euler, rk4, rk23, rk45, esdirk32):
        def solve(start, stop, h):
            problem = InitialValueProblem(lambda t, y: (0.0,), start, (1.0,), stop)
            if method in (euler, rk4):
                return method(problem, h, max_steps=2)
            return method(problem, initial_step=h, max_step=h, max_steps=2)

        assert solve(-3.0, 0.1, 2.0).times == (-3.0, -1.0, 0.1)
        with TestCase().assertRaisesRegex(IntegrationError, "advances time|below min_step"):
            solve(2.0**53, 2.0**53 + 4, 1.0)


def test_hermite_interpolation_uses_the_distance_between_stored_nodes():
    t = 1.0
    h = 1.25 * math.ulp(t)
    stop = t + h
    width = stop - t
    assert width != h and (stop - t) / width == 1.0
    theta = (stop - t) / h
    # Zero endpoint slopes and values 0, 1 give 3 theta^2 - 2 theta^3.
    assert theta == 0.8 and 3*theta**2 - 2*theta**3 < 1.0


def test_schur_reduction_outside_the_bdf3_sector():
    import numpy as np

    def reduce_polynomial(a):
        while len(a) > 1:
            upper, lower = abs(a[-1])**2, abs(a[0])**2
            if len(a) == 2 and upper == lower:
                return True
            if abs(upper - lower) <= 2**-40 * (upper + lower):
                return None
            if upper < lower:
                return False
            a = [a[-1].conjugate()*a[k] - a[0]*a[-1-k].conjugate()
                 for k in range(1, len(a))]
        return True

    # Two stable continuous modes, both outside the guaranteed sector.
    for z, stable in ((-0.05 + 1.3j, False), (-0.05 + 5j, True)):
        coefficients = [-2, 9, -18, 11 - 6*z]
        roots = np.roots(coefficients[::-1])
        assert min(abs(abs(r) - 1) for r in roots) > 1e-4
        assert all(abs(r) < 1 for r in roots) is stable
        assert reduce_polynomial(coefficients) is stable
    assert reduce_polynomial([-1, 1]) is True
    assert reduce_polynomial([1, -2, 1]) is None
    assert reduce_polynomial([1, 0, 1]) is None


def test_liqss_restarts_the_reference_even_if_the_message_is_unchanged():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers import advanced_qss as aq

    for method in (aq.liqss1, aq.mliqss1):
        a = -1.0 + 2.0**-50
        first = 2.0**50
        problem = InitialValueProblem(
            lambda t, x: (1 + a*x[0],), 0.0, (0.0,), 1.5*first, autonomous=True
        )
        result = method(problem, 1.0, jacobian=lambda t, x: [[a]], max_events=3)
        assert result.times == (0.0, first, 1.5*first)
        assert result.states == ((0.0,), (1.0,), (1.5,))
        # At x=1 the old band is exhausted. A new band has no further
        # crossing before the end, even though both messages are q=1.
        state = [1.0, 1.0/first]
        assert aq._boundary_time(state, [0.0], 1.0, first/2) == 0.0
        assert aq._boundary_time(state, [1.0], 1.0, first/2) == math.inf


def test_liqss_regrouping_moves_the_stored_polynomial_root():
    from argesim_benchmarks.solvers import advanced_qss as aq

    a = -49.0
    q = aq._damped_liqss2_candidate([0, 1, 0.5], [0, 0], [1, 1], a, 1.0)
    rhs = [a*v + 1 for v in q]
    u = aq._input_coefficients(0, [q], [rhs], [[a]], 2)
    direct = aq._estimated_derivative_polynomial(a, q, u, 2)
    regrouped = [a*rhs[0] + u[1], a*rhs[1]]
    assert -Fraction(direct[0]) / Fraction(direct[1]) == 1
    assert -Fraction(regrouped[0]) / Fraction(regrouped[1]) == Fraction(39, 49)


def test_conservative_messages_are_validated_before_horizon_filtering():
    from unittest import TestCase

    from nsa_devs.hypertime import HyperTime
    from nsa_devs.pdes import (
        ConservativePdesEngine, InitialPdesEvent, LogicalProcessSpec, PdesModel,
    )

    time = HyperTime.at

    def send(state, stamp, payload, sender):
        return state, [(1, time(2, 1), payload)]

    processes = [LogicalProcessSpec(i, (), send) for i in (0, 1)]
    model = PdesModel(processes, [], edge_lookaheads={(0, 1): time(0, 1), (1, 0): time(0, 1)})
    assert model.find_zero_lookahead_cycle() is None
    assert model.find_zero_lookahead_cycle(require_macro_progress=True) is not None
    with TestCase().assertRaisesRegex(ValueError, "zero-lookahead"):
        ConservativePdesEngine(model)
    seed = InitialPdesEvent(0, time(0), "seed")
    model = PdesModel(processes, [seed], edge_lookaheads={(0, 1): time(3)})
    with TestCase().assertRaisesRegex(ValueError, "violated lookahead"):
        ConservativePdesEngine(model).run(until=1)


def test_equal_absolute_collision_times_do_not_require_a_negative_step():
    # The first contact of three disjoint pairs precedes two simultaneous
    # contacts. The second pair must not advance the clock past the third.
    import heapq

    unit = math.ulp(1.0)
    pairs = ((-3 - 4*unit, -2.0), (-2.5*unit, 0.0), (2.0, 3 + 4*unit))
    events = [(right - left - unit, i) for i, (left, right) in enumerate(pairs)]
    heapq.heapify(events)
    first, i = heapq.heappop(events)
    second, j = heapq.heappop(events)
    third, k = heapq.heappop(events)
    assert (i, j, k) == (1, 0, 2)
    assert second == third == 1 + 3*unit
    dt = second - first
    assert third - (first + dt) == -unit
    assert third - second == 0.0


def test_reduced_model_gain_and_time_error_are_separate_checks():
    import numpy as np

    from argesim_benchmarks.solvers.control.rom import GalerkinROM, PODBasis

    basis = PODBasis(np.zeros(2), np.eye(2), np.ones(2), np.array([0.5, 1.0]), 1.0, False)
    model = GalerkinROM(
        basis, np.array([[-1.0, 12.0], [0.0, -1.0]]), np.zeros((2, 1)), np.zeros(2)
    )

    def advance(x):
        return model.step_rk4(x, 1.0, np.zeros(1))

    propagator = np.column_stack([advance(x) for x in np.eye(2)])
    assert np.allclose(propagator, [[3/8, 4], [0, 3/8]], atol=1e-14, rtol=0)
    assert np.linalg.norm(propagator, 2) > 4
    assert np.linalg.norm(advance(np.zeros(2))) == 0
    # On the first coordinate gain is below 1 but the time error exceeds 1e-3.
    assert abs(propagator[0, 0] - math.exp(-1)) > 1e-3


def test_brentq_signature_and_resolution_diagnosis():
    from inspect import Parameter, signature
    from unittest import TestCase

    from argesim_benchmarks.solvers.roots import EventBracket, brentq

    params = signature(brentq).parameters
    assert tuple(params) == ("f", "a", "b", "tol", "maxiter", "return_bracket")
    assert all(p.kind == Parameter.POSITIONAL_OR_KEYWORD for p in list(params.values())[:5])
    assert params["return_bracket"].kind == Parameter.KEYWORD_ONLY
    assert [params[k].default for k in ("tol", "maxiter", "return_bracket")] == [1e-12, 100, False]
    assert brentq(f=lambda x: x, a=-1, b=1) == 0
    with TestCase().assertRaises(TypeError):
        brentq(float, -1, 1, 1e-12, 100, True)
    a, b = 1.0, math.nextafter(1.0, math.inf)

    def g(x):
        return 2 * ((x - a) / (b - a)) - 1

    assert brentq(g, a, b, 2**-54, 100, return_bracket=True) == EventBracket(a, b, -1, 1)
    assert EventBracket(a, b, -1, 1).diagnosis == "time_resolution"
    assert EventBracket.__dataclass_params__.frozen


def test_hybrid_guard_uses_the_cubic_of_the_accepted_interval():
    from argesim_benchmarks.hybrid import _hermite_interpolate

    def value(x0, d0, x1, d1, h, s):
        return _hermite_interpolate((d0,), (x0,), (d1,), (x1,), h, s)[0]

    # 1 - 32*t**2*(1-t)**2 has zero endpoint slopes, but reaches -1 inside.
    assert value(1, 0, 1, 0, 1, 0.5) == 1
    assert value(1, 0, -1, 0, 0.5, 0.5) == 0
    # The normalized derivative of 2*t-t**2 at s=0 is 4 on [0,2].
    assert [value(0, 2, 0, -2, 2, k/4) for k in range(5)] == [0, 0.75, 1, 0.75, 0]


def test_qss_positive_wait_can_stall_the_internal_clock():
    from unittest import TestCase

    from argesim_benchmarks import InitialValueProblem, qss1
    from argesim_benchmarks.ivp import IntegrationError

    assert 0 < 2**-54 and 1 + 2**-54 == 1
    for field in (lambda q: 1 + 2**54*q, lambda q: 1 + 2**54*q*(2-q)):
        problem = InitialValueProblem(
            lambda t, z, field=field: (field(z[0]),), 0, (0,), 1+2**-51, autonomous=True,
        )
        with TestCase().assertRaisesRegex(IntegrationError, "cannot advance the clock"):
            qss1(problem, 1, simultaneous_tolerance=0, max_events=6)
    # Addition of t0 can collapse output stamps while elapsed time advances.
    shifted = InitialValueProblem(lambda t, z: (1.0,), 1, (0,), 1 + 2**-50, autonomous=True)
    trace = qss1(shifted, 2**-54, max_events=20)
    assert trace.times[0] == trace.times[1] and trace.states[1] == (2**-54,)
    assert trace.states[-1] == (2**-50,)


def test_qss_calendar_preserves_the_first_signed_contact():
    # For affine segments the isolated time can be carried as a rational.
    from argesim_benchmarks import InitialValueProblem, qss1

    def first(origin, slope, quantum):
        wait = quantum / abs(slope)
        due = origin + wait
        assert math.isfinite(float(due)) and float(due) > float(origin)
        signed = quantum if slope > 0 else -quantum
        return due, signed

    # Early, late and exact projections of one event onto a clock of spacing 1.
    origin = Fraction(2**52)
    horizon = origin + 2
    for sign in (-1, 1):
        for quantum in (Fraction(5, 4), Fraction(3, 4), Fraction(1)):
            due, signed = first(origin, sign, quantum)
            assert Fraction(float(due)) - origin == 1
            assert sign * (due - origin) == signed
            assert (sign * (Fraction(float(due)) - origin) == signed) == (quantum == 1)
            final = signed + (sign - signed) * (horizon - due)
            assert final == sign * (1 if quantum == 1 else Fraction(17, 16))
            # The implementation uses elapsed time for shifted starts.
            ivp = InitialValueProblem(
                lambda t, z, sign=sign: (sign - z[0],),
                float(origin), (0.,), float(horizon), autonomous=True,
            )
            trace = qss1(ivp, float(quantum), simultaneous_tolerance=0.)
            assert trace.states[1] == (float(signed),)
            assert trace.final_state == (float(final),)

    # After an input changes at 1, distinct contacts share a float. Another
    # interior contact rounds to the horizon. Neither comparison may use it.
    start = Fraction(1)
    rate = 2**52
    end = start + Fraction(2, rate)
    for sign in (-1, 1):
        slope = sign * rate
        d = Fraction(5, 4)
        def field(value, sign=sign):
            u = sign * value / d
            return sign * (d * (1-u)**2 + rate*u*(2-u))

        initial, q = first(Fraction(0), field(0), d)
        assert initial == start and q == sign*d and field(q) == slope
        events = [first(start, slope, Fraction(k, 4)) for k in (3, 4, 5, 7)]
        a, b, c, last = (time for time, _ in events)
        assert a < b < c < last < end
        assert float(a) == float(b) == float(c) and float(last) == float(end)
        for time, contact in events:
            assert slope * (time - start) == contact
        assert q + slope * (c - initial) == sign * Fraction(5, 2)
        assert q + slope * (Fraction(float(c)) - initial) == sign * Fraction(9, 4)


def test_liqss_exact_affine_forecast_and_stored_forecast():
    from argesim_benchmarks.solvers import advanced_qss as aq

    # Teaching reference for the unpaired, in-band damped solution.
    # Preserve the raw affine data, then evaluate with the fresh inputs.
    def reference(a, old, fresh):
        slope = -Fraction(old[1], a)
        offset = (slope - old[0]) / a
        assert a < 0 and abs(offset) <= 1
        u0, u1 = fresh
        p0 = a*a*offset + u1 + a*u0
        p1 = a*a*slope + a*u1
        root = -p0 / p1 if p1 else math.inf
        direction = root if 0 < root <= 2 else math.inf
        return (offset, slope), (p0, p1), direction

    exact, coeffs, wait = reference(-49, (1, 1), (1, 1))
    assert exact == (Fraction(48, 2401), Fraction(1, 49))
    assert coeffs == (0, 0) and wait == math.inf
    assert -49*exact[0]+1 == exact[1] and -49*exact[1]+1 == 0  # x == q_minus
    q = aq._damped_liqss2_candidate([0, 1, 0.5], [0, 0], [1, 1], -49., 1.)
    assert q == list(map(float, exact))
    residual = [2401*Fraction(q[0])-48, 2401*Fraction(q[1])-49]
    assert -residual[0] / residual[1] == Fraction(50, 49)
    rhs = [1 - 49*v for v in q]
    u = aq._input_coefficients(0, [q], [rhs], [[-49.]], 2)
    d = aq._estimated_derivative_polynomial(-49., q, u, 2)
    assert d == [2**-47, -2**-47]
    assert aq._boundary_time([0, rhs[0], rhs[1]/2], [0, q[1]], 1., 2.) == math.inf
    assert aq.first_positive_root(d, 2., time_tolerance=1e-12) == 1
    # A changed input can make precisely the same small coefficients genuine.
    _, changed, hit = reference(-1, (0, 0), (0, Fraction(1, 2**47)))
    assert changed == tuple(d) and hit == 1
    # Recompute after changing a neighbor with a nonzero, rounded old message.
    for sign, stored_hit in ((-1, math.inf), (1, 0.04)):
        shift = Fraction(sign, 2**47)
        fresh = (1, 1 + shift)
        _, _, raw_hit = reference(-49, (1, 1), fresh)
        assert raw_hit == Fraction(1, 49)
        neighbor = list(map(float, fresh))
        rates = [value - 49*v for value, v in zip(neighbor, q, strict=True)]
        inputs = aq._input_coefficients(
            0, [q, neighbor], [rates, [neighbor[1], 0.]], [[-49., 1.], [0., 0.]], 2,
        )
        polynomial = aq._estimated_derivative_polynomial(-49., q, inputs, 2)
        assert aq.first_positive_root(polynomial, 2., time_tolerance=1e-12) == stored_hit
        assert aq._boundary_time([0., rates[0], rates[1]/2], [0., q[1]], 1., 2.) == math.inf
    for scale in (1, 2**-500):
        root = aq.first_positive_root([2.1*scale, -1.1*scale], 2., time_tolerance=1e-12)
        assert abs(root - 21/11) < 1e-11


def test_reference_method_uses_the_first_applicable_complete_entry():
    # The explicit third-order stability polynomial grows in the stiff pilot.
    z = Fraction(-10)
    assert 1 + z + z*z/2 + z**3/6 == Fraction(-377, 3)
    candidates = [("rk45", {"nonstiff"}), ("esdirk32", {"stiff"}), ("Radau", {"stiff"})]

    def first(ordered, required):
        return next((name for name, supported in ordered if required <= supported), None)

    assert first(candidates, {"stiff"}) == "esdirk32"
    assert first(reversed(candidates), {"stiff"}) == "Radau"
    assert first(candidates, {"stiff", "event"}) is None
    candidates.append(("Radau + brentq", {"stiff", "event"}))
    assert first(candidates, {"stiff", "event"}) == "Radau + brentq"


def test_fsal_trials_follow_the_two_documented_failure_policies():
    from unittest import TestCase

    from argesim_benchmarks.ivp import InitialValueProblem, IntegrationError
    from argesim_benchmarks.solvers.embedded23 import rk23
    from argesim_benchmarks.solvers.explicit import rk45

    zero = InitialValueProblem(lambda t, y: (0.0,), 0, (1,), 1)
    for kernel, growth in ((rk23, 5), (rk45, 10)):
        run = kernel(zero, initial_step=1 / 32)
        assert run.times[:3] == (0, 1 / 32, (1 + growth) / 32)
        assert run.stats.rejected_steps == 0

    calls = []

    def fail_second_call(t, y):
        calls.append(t)
        return (math.nan if len(calls) == 2 else 0.0,)

    problem = InitialValueProblem(fail_second_call, 0, (1,), 1)
    retry = rk23(problem, initial_step=1 / 4, min_step=1 / 32)
    assert retry.times[1] == 1 / 8
    assert retry.stats.rejected_steps == 1
    assert retry.stats.rhs_evaluations == len(calls)
    assert calls.count(0) == 1

    for kernel, minimum, reason in (
        (rk23, 1 / 4, "at min_step"),
        (rk45, 1 / 32, "non-finite derivative"),
    ):
        calls.clear()
        with TestCase().assertRaisesRegex(IntegrationError, reason):
            kernel(problem, initial_step=1 / 4, min_step=minimum)
        assert len(calls) == 2 and calls[0] == 0

    # A finite ratio can silently become zero if the RMS denominator overflows.
    from argesim_benchmarks.solvers.explicit import _rms_error

    problem = InitialValueProblem(lambda t, y: (1e305*t**5,), 0, (1e308,), 1)
    assert 1.75e308 + 0.1*1e308 == math.inf
    for kernel in (rk23, rk45):
        run = kernel(problem, initial_step=1, min_step=1, atol=1.75e308, rtol=0.1)
        assert run.times == (0, 1) and run.states[-1][0] > 1e308
        assert _rms_error([1e305], [1e308], run.states[-1], [1.75e308], 0.1, kernel.__name__) == 0
    assert Fraction(10**305, 175*10**306 + 10**307) == Fraction(1, 1850)


def test_c19_source_scaling_and_mc_flux_differ_from_the_minmod_example():
    from argesim_benchmarks.models.c19_groundwater import C19Parameters, c19_rhs

    parameters = C19Parameters()
    rhs = c19_rhs(parameters, 11, 3, 1.0, 1.0, x_offset=-5.0, y_offset=-1.0)
    # Unit cell, central injection, no decay or facility.
    source = rhs(0.0, [0.0] * 33)
    assert source == rhs(0.0, [1.0] * 33)
    assert source[16] == 2 / (0.25 * 10) and sum(source) == source[16]

    # At (0, 1, 4) Minmod gives slope 1, MC gives 2. Both left traces
    # at the first interior face vanish. Transverse gradients vanish too.
    profile = [0.0, 1.0] + [4.0] * 9
    velocity = parameters.pore_velocity_x
    dispersion = parameters.dispersivity * velocity
    minmod_rate = -velocity * (1 + 1 / 2) + dispersion * (4 - 2)
    assert math.isclose(minmod_rate - rhs(0.0, profile * 3)[1], velocity / 2)
    chapter, = (CANONICAL / "band3").glob("ch26_*.tex")
    text = chapter.read_text(encoding="ascii")
    assert "MC-Begrenzer mit RK4" in text and "Upwind erster Ordnung" in text


def test_cavity_tick_mapping_depends_on_wall_placement():
    # The wall nodes span N-1 intervals. Halfway walls enclose N.
    assert Fraction(350000 * 64, 256) == 87500
    halfway = Fraction(350000 * 65, 257)
    assert 88521 < halfway < 88522
    assert round(float(halfway), 1) == 88521.4
    n = 49152
    expected = float(Fraction(n * 65, 257))
    through_time = n * 0.05 / 257 * 65 / 0.05
    assert abs(through_time - expected) <= math.ulp(expected)
    assert expected != n / 4


def test_brent_scaled_secant_and_resolution_modes_match_the_printed_algorithms():
    from argesim_benchmarks.solvers.roots import EventBracket, brentq

    calls = []

    def linear(x):
        calls.append(x)
        return x - 1.5

    assert brentq(linear, 0.0, 4.0) == 1.5
    assert calls[:3] == [0.0, 4.0, math.nextafter(1.5, 0.0)]
    lo, hi = 1.0, math.nextafter(1.0, math.inf)
    target = (Fraction(lo) + Fraction(hi)) / 2

    def residual(x):
        return float(Fraction(x) - target)

    for a, b in ((lo, hi), (hi, lo)):
        assert brentq(residual, a, b, tol=2.0**-54) == lo
        bracket = brentq(residual, a, b, tol=2.0**-54, return_bracket=True)
        assert bracket == EventBracket(lo, hi, residual(lo), residual(hi))

    for glob, label in (("band1/ch03_*.tex", "I_3_brent"), ("band2/ch15_*.tex", "II_5_brent_ulp")):
        path, = CANONICAL.glob(glob)
        text = path.read_text(encoding="ascii")
        block = text.split(r"\label{alg:" + label + "}", 1)[1].split(r"\end{algorithmus}", 1)[0]
        assert r"s=a L(u,v,w)+b L(v,u,w)+c L(w,u,v)" in block
        assert r"s=b-\frac{(b-a)v}{v-u}" in block
        assert r"return\_bracket" in block.split(r"\textbf{Ausgabe:", 1)[0]
        assert "bei Gleichstand den linken" in block
        if label == "I_3_brent":
            assert repr(calls[2]).replace(".", "{,}") in block


def test_cp2_string_profile_errors_keep_grid_and_time_distinct():
    from argesim_benchmarks.models.cp2_parallel_and_distributed import (
        CP2SwingingRopeParameters,
        cp2_swinging_rope_implicit,
    )

    source = next((CANONICAL / "band3").glob("ch27_*.tex")).read_text(encoding="ascii")
    section = source.split(r"\label{subsec:III_5_string}", 1)[1].split(r"\bookfigure", 1)[0]
    archive = json.loads((ROOT / "docs/evidence/cp2-operators.json").read_bytes())["rope"]["canonical"]

    def pluck(x):
        # Odd, 2L-periodic extension of the initial triangle (L = 0.5 m).
        y = (x + 0.5) % 1.0 - 0.5
        return math.copysign(0.2 * min(abs(y), 0.5 - abs(y)), y)

    def norm(field):
        return math.sqrt(math.fsum(x * x for x in field))

    def error(field, reference):
        return norm(a - b for a, b in zip(field, reference, strict=True)) / norm(reference)

    rows = []
    for nodes in (65, 501):
        parameters = CP2SwingingRopeParameters(interior_points=nodes - 2)
        assert (parameters.length, parameters.nu, parameters.h) == (0.5, 0.06, 0.05)
        h = 0.01
        result = cp2_swinging_rope_implicit(
            parameters=parameters, time_step=h, t_bound=8, positions=(), snapshot_times=(5, 8)
        )
        x = result.snapshot_positions
        assert len(x) == nodes
        # Central differences with the half acceleration term on the first step.
        previous = current = list(map(pluck, x))
        courant = h * parameters.nu * (nodes - 1) / parameters.length
        for step in range(1, 801):
            scale = courant**2 * (0.5 if step == 1 else 1.0)
            interior = [
                2 * current[j] - previous[j]
                + scale * (current[j - 1] - 2 * current[j] + current[j + 1])
                for j in range(1, nodes - 1)
            ]
            previous, current = current, [0.0, *interior, 0.0]
            if step not in (500, 800):
                continue
            t = step // 100
            i = int(step == 800)
            ref = [(pluck(p - 0.06 * t) + pluck(p + 0.06 * t)) / 2 for p in x]
            newmark, verlet = error(result.snapshots[i], ref), error(current, ref)
            item = archive[str(nodes)][i]
            assert item["time_s"] == t
            assert math.isclose(newmark, item["newmark_relative_l2"], abs_tol=1e-11)
            rows.append(f"{nodes} & {t} & {100 * newmark:.3f} & {100 * verlet:.3f}")
    actual = [line.strip().removesuffix(r"\\").strip().replace("{,}", ".")
              for line in section.splitlines() if re.match(r"\s*(65|501)\s*&", line)]
    assert actual == rows
    assert "Auslenkung" in section and "d'Alembert" in section
    assert "Energie-/Profilfehler" not in section


def test_simplified_newton_uses_unrounded_vectors_for_residuals():
    source = next((CANONICAL / "band2").glob("ch13_*.tex")).read_text(encoding="ascii")
    example = source.split(r"\label{bsp:II_3_newton_fd}", 1)[1].split(r"\end{rechenbeispiel}", 1)[0]

    def residual(x, y):
        return (11 * x - y) / 10 - 1, 11 * y - x**2 / 10 - Fraction(1, 2)

    x, y = Fraction(138, 151), Fraction(8, 151)
    first, second = residual(x, y)
    assert first == 0 and second == Fraction(-169, 228010)
    # First row enforces dy = 11 dx. The second row is frozen at x = 1.
    dx = -second / (121 - Fraction(1, 5))
    assert dx == Fraction(169, 27543608)
    u, v = residual(x + dx, y + 11 * dx)
    assert u == 0 and math.isclose(float(v), 1.05644477698e-7, rel_tol=1e-10)
    rounded = residual(Fraction("0.913913"), Fraction("0.053048"))
    assert math.hypot(*rounded) > 40 * float(v)
    for term in (r"\frac{1}{151}", r"-\frac{169}{228010}", r"\frac{169}{27543608}",
                 r"1{,}056\cdot 10^{-7}"):
        assert term in example


def test_two_tone_figure_tracks_its_signal_and_one_sided_amplitudes():
    count, sample_rate = 160, 4000
    signal = [
        math.cos(math.tau * 50 * n / sample_rate)
        + 0.5 * math.cos(math.tau * 200 * n / sample_rate)
        for n in range(count)
    ]
    for frequency, k, amplitude in ((50, 2, 1), (200, 8, 0.5)):
        assert frequency == k * sample_rate // count
        coefficient = sum(
            val * cmath.exp(-1j * math.tau * k * n / count)
            for n, val in enumerate(signal)
        ) / count
        assert math.isclose(2 * abs(coefficient), amplitude, abs_tol=1e-12)

    chapter = next((CANONICAL / "band1").glob("ch03_*.tex")).read_text()
    figure = chapter.split(r"\begin{picture}(142,43)", 1)[1].split(r"\end{picture}", 1)[0]
    coordinates = re.findall(r"^\\qbezier\((\d+\.\d+),(\d+\.\d+)\)", figure, re.MULTILINE)
    assert len(coordinates) == count
    for n, (x, y) in enumerate(coordinates):
        assert math.isclose(float(x), 3 + 60 * n / count, abs_tol=0.00051)
        assert math.isclose(float(y), 18 + 8 * signal[n], abs_tol=0.00051)
    for x in (94, 124):
        assert rf"\put({x},4){{\line(0,1){{2}}}}" in figure
        assert rf"\put({x},5){{\color" in figure


def test_euler_stability_ratio_does_not_depend_on_time_units():
    for rate in (1, 10**6):
        step = 1 / (100 * rate)
        assert math.isclose(step / (2 / rate), 1 / 200)
        result = 1.0
        for _ in range(100):
            result += step * (-rate * result)
        assert math.isclose(result, 0.36603234, abs_tol=5e-9)
    chapter = next((CANONICAL / "band2").glob("ch17_*.tex")).read_text()
    assert "0{,}36603234" in chapter
    assert "dimensionsbehaftete Rate" in chapter
    assert r"a \gg 1" not in chapter


def test_pipeline_contract_and_both_amortization_cases():
    chapter = (CANONICAL / "band3/ch30_neural_operators.tex").read_text()
    block = chapter.split(r"\label{alg:III_8_pipeline}", 1)[1].split(r"\end{algorithmus}", 1)[0]
    for token in ("Ausgabe", "Trajektorien-ID", "Fehler", "kein g", "Checkpoint", "300 Abfragen"):
        assert token in block
    for classic, expected in ((0.5, 300.0), (0.1, math.inf), (0.05, math.inf)):
        budget = ComputeBudgetRecord("fixture", 1, 0, 100, 20, 0.1, classic)
        assert budget.breakeven_queries == expected

    # breakeven_queries uses a sentinel whenever per-query savings are nonpositive.
    for classic, tied in ((2, [0]), (1, [0, 1, 2]), (0, [0])):
        budget = ComputeBudgetRecord("zero", 1, 0, 0, 0, 1, classic)
        assert budget.breakeven_queries == (0 if classic > 1 else math.inf)
        assert [m for m in range(3) if m == m*classic] == tied
        assert [m for m in range(3) if m < m*classic] == ([1, 2] if classic > 1 else [])
    assert math.ceil(50 / (Fraction("0.3") - Fraction("0.1"))) == 250
    assert math.ceil(50 / (0.3 - 0.1)) == 251


def test_two_node_dual_witness_is_scoped_and_recomputes_exactly():
    matrix = ((3, -1), (-1, 3))

    def apply(values):
        return tuple(sum(a * b for a, b in zip(row, values, strict=True)) for row in matrix)

    exact = (Fraction(3, 8), Fraction(1, 8))
    proposal = (Fraction(1, 3), 0)
    witness = (Fraction(1, 8), Fraction(1, 3))
    assert apply(exact) == (1, 0)
    residual = tuple(b - a for a, b in zip(apply(proposal), (1, 0), strict=True))
    dual_defect = tuple(b - a for a, b in zip(apply(witness), (0, 1), strict=True))
    estimate = proposal[1] + sum(a * b for a, b in zip(witness, residual, strict=True))
    bound = sum(map(abs, dual_defect)) * max(map(abs, residual))
    assert estimate == Fraction(1, 9)
    assert abs(exact[1] - estimate) == Fraction(1, 72) <= bound == Fraction(1, 18)
    chapter = (CANONICAL / "band3/ch31_fehler_ood_uq_hybrid.tex").read_text()
    assert "Zweiknotenmodell" in chapter
    assert "FNO-Rollout" in chapter
    assert "1/72" in chapter


def test_listing_crosswalk_uses_exact_inventory_spans():
    inventory = QUALITY / "v12/listing-inventory.csv"
    with inventory.open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    evidence = (QUALITY / "v12/listings-provenance-evidence.md").read_text(encoding="ascii")
    spans = re.findall(r"^\| (\d+) \| ([^:|]+):(\d+)-(\d+) \|", evidence, re.MULTILINE)
    assert len(spans) == len(rows) == 82
    for ordinal, (span, row) in enumerate(zip(spans, rows, strict=True), 1):
        number, chapter, first, last = span
        source = ROOT / row["path"]
        if source.parent.name == "appendices":
            expected = source.name[3]
        else:
            band = int(source.parent.name[-1])
            expected = "I" * band + "." + str(int(source.name[2:4]) - (0, 10, 22)[band - 1])
        assert (int(number), chapter) == (ordinal, expected)
        assert (first, last) == (row["candidate_line"], row["candidate_end_line"])
        lines = source.read_bytes().splitlines(keepends=True)
        body = b"".join(lines[int(first) - 1:int(last)]).strip()
        # Some environments share their final line with a following \endgroup.
        end = ("\\end{" + row["form"] + "}").encode("ascii")
        assert body.startswith(("\\begin{" + row["form"] + "}").encode("ascii"))
        assert body.index(end) >= len(body) - len(lines[int(last) - 1])
        block = body[:body.index(end) + len(end)]
        assert hashlib.sha256(block).hexdigest() == row["candidate_sha256"]

    push, = (r for r in rows if r["path"].endswith("/ch21_pde_lbm_solver.tex")
             and r["kind"] == "API_OR_IMPLEMENTATION")
    caption = "[printed push loop]"
    assert evidence.count(caption) == 1
    assert f"{caption}(../../../../{push['path']}#L{push['candidate_line']})" in evidence


def test_d2q9_neighbors_and_measured_layout_ratio():
    performance = next((CANONICAL / "band2").glob("ch22_*.tex")).read_text()
    studies = next((CANONICAL / "band3").glob("ch28_*.tex")).read_text()
    # Each internal crossing adds two diagonal neighbors. Each pair sends both ways.
    for rows, cols, expected in ((1, 8, 10766), (2, 4, 6140)):
        cuts = rows + cols - 2
        crossings = (rows - 1) * (cols - 1)
        pairs = (rows - 1) * cols + (cols - 1) * rows + 2 * crossings
        assert 2 * cuts * (3 * 257 - 2) - 4 * crossings == expected
        assert f"${2 * pairs}$ gerichtete Rangbeziehungen" in studies
    assert r"$7$ Rangpaaren" in performance
    archive = ROOT / "docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json"
    layout = json.loads(archive.read_bytes())["benchmarks"]["lbm_d2q9_aos_vs_soa"]
    ratio = layout["aos"]["wall_s"] / layout["soa"]["wall_s"]
    row, = (line for line in studies.splitlines() if "Lokal: LBM C++20" in line)
    assert f"{ratio:.3f}".replace(".", "{,}") in row
    assert "L2/L3-resident" not in row


def test_mpi_halo_layouts_use_their_own_measurements():
    data = ROOT / "docs/lehrbuch/gesamtausgabe/rechenlabor/pdes_partitionierung"
    with ZipFile(data / "PDES_Partitionierung_Messpaket.zip") as archive:
        runs = [json.loads(line) for line in archive.read("d2q9_paired.jsonl").splitlines()]
        kernel = archive.read("d2q9_halos.cpp")
    assert b"st=(n+15)/16*16" in kernel and b"sb[i]=b[si[i]]" in kernel
    assert all(r["steps"] == 1024 and r["equal_published_solver"] for r in runs)

    def runtime(px, py):
        times = [r["kernel_s"] for r in runs if (r["px"], r["py"]) == (px, py)]
        assert len(times) == 3
        return median(times)

    studies = next((CANONICAL / "band3").glob("ch28_*.tex")).read_text()
    solution = (CANONICAL / "appendices/appE_band3_p1_loesungen.tex").read_text()
    performance = next((CANONICAL / "band2").glob("ch22_*.tex")).read_text()
    assert "geschlossener Speicherblock" not in performance and "Strided Packen im Cache" not in performance
    assert r"$272$" in performance and r"\texttt{MPI\_Alltoallv}" in performance
    assert "C/NumPy-Row-Major" not in solution and "Langlaufsieger" not in studies
    assert r'Nicht-zusammenh\"angendes Kopieren' not in studies
    svg = ROOT / "book/figures/band3/fig_III_06b_mpi_row_vs_tile_halo_v11.svg"
    labels = [node.text for node in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}text")]
    assert not any("Cache" in label or "Sieger" in label for label in labels)
    for px, py in ((1, 8), (2, 4), (4, 2), (8, 1)):
        ratio = f"{runtime(1, 1) / runtime(px, py):.3f}"
        value = ratio.replace(".", "{,}")
        pair = rf"${px}\times {py}$ (${value}$)"
        assert pair in studies and pair in solution
        if py >= 4:
            assert "S\u2088 = " + ratio.replace(".", ",") in labels
    with ZipFile(data / "Skalierung_Messdaten.zip") as archive:
        base, full = (json.loads(archive.read(f"mpi/log-{p}.json")) for p in (1, 8))
    assert base["steps"] == full["steps"] == 350000
    assert (full["px"], full["py"]) == (2, 4)
    assert round(base["kernel_s"] / full["kernel_s"], 3) == 2.553


def test_c19r_graph_cuts_and_committed_exports_stay_paired():
    data = ROOT / "docs/lehrbuch/gesamtausgabe/rechenlabor/pdes_partitionierung"
    with ZipFile(data / "PDES_Partitionierung_Messpaket.zip") as archive:
        cuts = json.loads(archive.read("c19_nom/maps.json"))
        runs = [json.loads(line) for line in archive.read("c19_nom/cons.jsonl").splitlines()]
    svg = ROOT / "book/figures/band3/fig_III_06b_mpi_row_vs_tile_halo_v11.svg"
    labels = [node.text for node in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}text")]
    for layout, title in (("weighted", "Gewichtete Streifen"), ("tiles", "Kacheln")):
        grid, = (r for r in cuts if r["ranks"] == 8 and r["layout"] == layout)
        run, = (r for r in runs if r["ranks"] == 8 and r["layout"] == layout)
        assert run["verified"] and run["mode"] == "conservative"
        edges = 33 * len(grid["cx"]) + 65 * len(grid["cy"])
        assert edges == grid["physical_edges"]
        exports = f"{run['committed_exports']:,}".replace(",", ".")
        first = labels.index(title)
        assert labels[first + 1:first + 3] == [f"{edges} Schnittkanten", f"{exports} Grenzmeldungen"]


def test_c21_residual_bound_matches_the_archived_run():
    archive = ROOT / "docs/evidence/c21-idas.json"
    run = json.loads(archive.read_bytes(), parse_float=Fraction)
    assert run["samples"] == 75960 and run["duration_s"] == Fraction(500, 10**6)
    assert run["idas_events"] == 149
    assert 0 <= Fraction("2.193e-10") - run["max_residual"] < Fraction("1e-13")
    chapter = next((CANONICAL / "band3").glob("ch24_*.tex")).read_text()
    reference, = (line for line in chapter.splitlines() if archive.name in line)
    assert r"75\,960" in reference and r"\le 2{,}193 \cdot 10^{-10}" in reference
    guide = json.loads((QUALITY / "leitbeispiele/LB-02.json").read_bytes())
    for entry in (
        next(s for s in guide["analytical_references"] if "IDAS" in s),
        guide["learning_progression_14_stages"]["10_numerical_verification"],
    ):
        assert archive.name in entry and "<= 2.193e-10" in entry


def test_dortmund_report_is_identified_before_page_references():
    for chapter in ("ch27", "ch31"):
        text = next((CANONICAL / "band3").glob(f"{chapter}_*.tex")).read_text()
        assert text.index("Dortmund-Solverbausteine") < text.index("SB, S.~")


def test_c10_documented_seed_42_matches_the_pooled_statistics():
    from argesim_benchmarks.models.c10_dining_philosophers import c10_task_a

    report = (ROOT / "argesim_benchmarks/models/c10_validation.md").read_text()
    result = c10_task_a()
    row, = (line for line in report.splitlines() if "Our Model Output" in line)
    assert "`seed=42`" in row
    assert f"| {result.overall_avg_waiting_time:.6f} time units |" in row
    assert f"| {result.overall_chopstick_utilisation:.6%} |" in row
    assert f"deadlock time {result.termination_time}." in report


def test_des_examples_distinguish_reference_errors_and_generated_order_books():
    chapter = next((CANONICAL / "band3").glob("ch25_*.tex")).read_text()
    solution = (CANONICAL / "appendices/appE_band3_p1_loesungen.tex").read_text()
    solution = solution.split(r"\label{sol:III_3_5}", 1)[1].split(r"\end{enumerate}", 1)[0]
    catalog = (CANONICAL / "appendices/appB_argesim_katalog_migration.tex").read_text()
    runs = json.loads((ROOT / "docs/C02_PALLET_STUDY_20261120.json").read_bytes())["runs"]
    by_load = {r["num_pallets"]: r for r in runs}
    assert all(not by_load[n]["deadlock"] for n in (13, 14, 25, 49))
    assert by_load[50]["deadlock"]
    for field, target in (("throughput", 1439), ("average_throughput_time", 396)):
        deviation = 100 * (by_load[25][field] / target - 1)
        assert f"{deviation:+.2f}".replace(".", "{,}") in solution
    archive = json.loads((ROOT / "docs/C20_EXPERIMENT_20261120.json").read_bytes())
    books = {r["order_book_sha256"] for r in archive["runs"]}
    assert len(books) == 9 and len(archive["runs"]) == 360
    assert r"$3\cdot3\cdot4\cdot10=360$" in catalog
    assert r"$360$~Archivl\"aufe, $36$~Transportpr\"ufungen" in chapter
    assert sum(r["flow_audit"] is not None for r in archive["runs"]) == 36
    assert "11~Abw." not in chapter
    assert r"Nacharbeits-Bilanz in \texttt{HyperTime}" not in chapter


def test_ladder_direct_refill_discards_the_old_horizon():
    queue = LadderQueue(threshold=2)
    for t in (1, 2, 3, 4):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.pop().time == HyperTime.at(1)
    assert queue._top_start == 5
    for t in (7, 9):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert [queue.pop().time.macro for _ in range(4)] == [2, 3, 4, 7]
    assert queue._top_start is None
    queue.push(HyperTime.at(8), "8", lambda: None)
    assert [queue.pop().time.macro for _ in range(2)] == [8, 9]

    algorithm = _ladder_algorithm()
    assert r"l\"osche $h$" in algorithm and r"h=\max(" in algorithm


def _ladder_algorithm():
    chapter = (CANONICAL / "band2/ch19_ereigniskalender_scheduler.tex").read_text(encoding="ascii")
    return chapter.split(r"\label{alg:II_9_ladder_rung}", 1)[1].split(r"\end{algorithmus}", 1)[0]


def test_ladder_group_size_and_bucket_count_are_distinct():
    queue = LadderQueue(threshold=2)
    for t in (1, 2, 3):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.peek().time == HyperTime.at(1)
    assert queue._rungs[0].nbuckets == 4
    algorithm = _ladder_algorithm()
    assert r"\abs{G}" in algorithm and r"\in G" in algorithm and r"\abs{B}" not in algorithm


def test_ladder_diagram_distinguishes_refill_threshold_from_capacity():
    queue = LadderQueue()
    for t in range(1, 33):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.peek().time == HyperTime.at(1)
    queue.push(HyperTime.at(33), "33", lambda: None)
    assert len(queue._bottom) == 33
    assert [queue.pop().time.macro for _ in range(33)] == list(range(1, 34))

    drawing = ROOT / "book/figures/band2/fig_II_09_scheduler_heap_calendar_ladder_v11.svg"
    labels = ElementTree.parse(drawing).iterfind(".//{*}text")
    text = " ".join("".join(node.itertext()).strip() for node in labels)
    assert "Standardschwelle" in text and "32" in text and "33" in text
    assert not re.search(r"\u2264\s*32", text)


def test_picard_uniqueness_metadata_agrees_with_the_generator():
    figure = "fig_I_04_picard_contraction_v11"
    folder = ROOT / "book/figures/band1"
    registry = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_bytes())
    (record,) = (r for r in registry["figures"] if r["figure_id"] == figure)
    purpose = record["didactic_purpose"]
    assert "can permit non-uniqueness" in purpose
    source = (ROOT / record["source_code"]).read_text(encoding="ascii")
    assert purpose in source
    svg = ElementTree.parse(folder / (figure + ".svg"))
    assert svg.findtext(".//{http://purl.org/dc/elements/1.1/}description") == purpose
    pdf = (folder / (figure + ".pdf")).read_bytes()
    assert b"/Subject (" + purpose.encode("ascii") + b")" in pdf


def test_generated_figures_and_inline_replacements_are_disjoint():
    directory = ROOT / "book/figures"
    registry = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_bytes())
    drawings = {r["figure_id"]: r for r in registry["figures"]}
    assert len(drawings) == len(registry["figures"])
    for path in (QUALITY / "leitbeispiele").glob("LB-*.json"):
        diagram = json.loads(path.read_bytes())["system_diagram"]
        assert diagram["primary_figure"] in drawings, path
        assert set(diagram.get("supporting_figures", [])) <= drawings.keys(), path
    inline = {k for k, r in drawings.items() if r.get("source_kind") == "inline_tex"}
    with (directory / "figure_registry.csv").open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    generated = {r["figure_id"]: r for r in rows}
    assert len(rows) == len(generated)
    assert drawings.keys() - inline == generated.keys()
    index = ROOT / "docs/quality/grand_revision/traceability/manifest_index.json"
    records = {r["figure_id"]: r for r in json.loads(index.read_bytes())["records"] if r["figure_id"]}
    assert records.keys() == generated.keys()
    for key, row in generated.items():
        assert row["traceability_id"] == records[key]["artifact_id"]
        if drawings[key]["verification_result"] == "pending":
            assert row["visual_check_status"] in {"pending", "pending_w05_w08"}
    for key in inline:
        row = drawings[key]
        source = (ROOT / row["source_code"]).read_bytes()
        label = ("\\label{" + row["book_location"] + "}").encode("ascii")
        block, = (b for b in re.findall(rb"\\begin\{figure\}.*?\\end\{figure\}", source, re.S)
                  if label in b)
        assert hashlib.sha256(block).hexdigest() == row["source_sha256"]
    assert {"fig_I_3_zwei_toene", "fig_III_07_c18_memory_v12", "fig_III_12_decision_map_v12"} <= inline
    retired = {"fig_III_07_sciml_c18_ident", "fig_III_12_method_selection_map"}
    assert retired.isdisjoint(drawings)
    for key in retired:
        for suffix in (".svg", ".pdf"):
            assert not (directory / "band3" / f"{key}{suffix}").exists()
    script = "book/figures/band3/generate_band3_figures.py"
    tree = ast.parse((ROOT / script).read_bytes())
    generators, = (node.value for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "GENERATORS" for t in node.targets))
    assert {row.elts[0].value for row in generators.elts} == {
        key for key, row in generated.items() if row["generator_script"] == script
    }
    groups = {
        "band0_learning_maps": {k for k in generated if k.startswith("fig_LB_")},
        "v11_new": {k for k in generated if k.endswith("_v11")},
        "v12_atlas": {k for k in generated if "_atlas_" in k},
        "v12_inline_tex": inline,
    }
    groups["v10_regenerated"] = drawings.keys() - set.union(*groups.values())
    assert registry["counts"] == {"total_figures": len(drawings), **{k: len(v) for k, v in groups.items()}}


def test_source_transfer_overview_fragment_tracks_its_heading():
    transfer = (QUALITY / "v12/source-transfer.md").read_text(encoding="ascii")
    overview = (QUALITY / "v12/v12-completion-overview.md").read_text(encoding="ascii")
    fragments = re.findall(r"\]\(v12-completion-overview\.md#([^)]+)\)", transfer)
    headings = re.findall(r"^## (Anchor evidence .+)$", overview, re.MULTILINE)
    assert len(headings) == 1
    assert headings[0].lower().replace(" ", "-") in fragments


def test_atlas_traceability_has_twenty_unique_embedded_drawings():
    intake_path = QUALITY / "figure_audit/atlas_v12_intake.json"
    intake = json.loads(intake_path.read_text())
    records = intake["figures"]
    paths = json.loads((ROOT / intake["signal_paths"]).read_text())
    explicit_ids = {f"fig_III_08_atlas_{key}" for key in paths if key != "source_locators"}
    ids = {item["figure_id"] for item in records}
    assert len(records) == len(ids) == 20
    bib = "\n".join(path.read_text() for path in CANONICAL.glob("*.bib"))
    bibliography_keys = set(re.findall(r"^@\w+\{([^,]+),", bib, re.MULTILINE))
    chapter = (ROOT / records[0]["chapter"]).read_text()
    atlas_dimensions = {}
    for item in records:
        assert chapter.count(r"\label{" + item["anchor"] + "}") == 1
        diagram = ElementTree.parse(ROOT / item["svg"]).getroot()
        height = 180 if item["figure_id"] in explicit_ids else 150
        assert diagram.attrib["viewBox"] == f"0 0 700 {height}"
        atlas_dimensions[item["figure_id"]] = ("700", str(height))
        assert diagram.find("{*}desc") is not None
        source = item["architecture_source"]
        assert source in bibliography_keys or source == "HybridCorrectedSolver in operators.py"
    for filename in ("figure_registry.csv", "figure_registry_band3_v11.csv"):
        with (ROOT / "book/figures" / filename).open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        registered = {row["figure_id"]: row for row in rows}
        assert len(registered) == len(rows)
        assert ids <= registered.keys()
        for fig, dimensions in atlas_dimensions.items():
            row = registered[fig]
            assert (row["print_width_pt"], row["print_height_pt"]) == dimensions
            if fig in explicit_ids:
                assert "book/figures/band3/atlas/signal_paths.json" in row["input_data_paths"].split(";")
    audit = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_text())
    registered = [row["figure_id"] for row in audit["figures"]]
    assert len(set(registered)) == len(registered) == audit["counts"]["total_figures"]
    assert ids <= set(registered)


def test_atlas_current_intake_matches_the_traceability_records():
    intake_path = QUALITY / "figure_audit/atlas_v12_intake.json"
    intake = intake_path.read_bytes()
    figures = {row["figure_id"]: row for row in json.loads(intake)["figures"]}
    traceability = ROOT / "docs/quality/grand_revision/traceability"
    fragment = json.loads((traceability / "manifests/v12_fig_atlas.json").read_text())
    index = json.loads((traceability / "manifest_index.json").read_text())
    indexed = {row["artifact_id"]: row for row in index["records"]}
    rows = {row["figure_id"]: row for row in fragment["records"]}
    current_intake = {
        "path": intake_path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(intake).hexdigest(),
    }
    assert rows.keys() == figures.keys()
    for figure_id, row in rows.items():
        assert row["config_sha256"] == hashlib.sha256((ROOT / row["config_path"]).read_bytes()).hexdigest()
        assert row["current_intake"] == current_intake
        assert row["data_path"] == figures[figure_id]["svg"]
        assert row["data_sha256"] == figures[figure_id]["svg_sha256"]
        assert indexed[row["artifact_id"]] == row


def test_appendix_covers_every_registered_family_and_cli_task():
    appendix = (CANONICAL / "appendices/appB_argesim_katalog_migration.tex").read_text()
    appendix = re.sub(r"(?<!\\)((?:\\\\)*)%[^\n]*", r"\1", appendix)
    labels = re.findall(r"\\label\{bm:([^}]+)\}", appendix)
    assert sorted(labels) == sorted(CONTRACTS)
    assert len(CONTRACTS) == 24
    assert sum(len(family.tasks) for family in CONTRACTS.values()) == 75
    assert "lokale Kennungen, keine offizielle numerische Abnahme" in appendix
    expected_pilots = {
        "C10": ("C10", "Diese lokale Konvention ist kein Nachweis"),
        "C13": ("C13R", "Die drei linearen Endpunkte belegen weder das nichtlineare A"),
        "C19R": ("C19R", r"Die lokale Nahfeldrechnung belegt keine Parit\"at der offiziellen A/B-Profile"),
        "CP2": ("CP2", "Ein gemeinsamer C2-Feld- und Zeitnachweis zum Originalaufbau ist damit nicht belegt"),
    }
    sections = re.split(r"(?m)^\\subsection\{", appendix)
    with (QUALITY / "v12/catalog-cli.csv").open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 75
    assert {(r["family"], r["local_cli_task"], r["local_entrypoint"], r["appendix_anchor"])
            for r in rows} == {
        (family, name, task.entrypoint, f"bm:{family}")
        for family, contract in CONTRACTS.items() for name, task in contract.tasks.items()
    }
    for family, contract in CONTRACTS.items():
        section, = (s for s in sections if rf"\label{{bm:{family}}}" in s)
        item, = (line for line in section.splitlines() if r"\item" in line and "CLI" in line)
        names = set(re.findall(r"\\texttt\{([^}]+)\}", item.replace(r"\allowbreak ", "")))
        assert contract.tasks.keys() <= names, (family, contract.tasks.keys() - names)
    for identifier, (pilot, limitation) in expected_pilots.items():
        section, = (s for s in sections if rf"\label{{bm:{identifier}}}" in s)
        heading = rf"\textbf{{Lehrpilot {pilot} (SNE~"
        assert section.count(heading) == 1, identifier
        assert limitation in " ".join(section.split(heading)[1].split()), identifier


def _resolve_drawn_edges(boxes, arrows):
    def endpoint(point):
        x, y = point
        matches = [
            name for (left, top, right, bottom), name in boxes
            if (x in (left, right) and top <= y <= bottom)
            or (y in (top, bottom) and left <= x <= right)
        ]
        assert len(matches) == 1, (point, matches)
        return matches[0]

    for points in arrows:
        for (x, y), (ex, ey) in zip(points, points[1:]):
            assert (x == ex) != (y == ey)
            for (left, top, right, bottom), name in boxes:
                if x == ex:
                    crosses = left < x < right and max(min(y, ey), top) < min(max(y, ey), bottom)
                else:
                    crosses = top < y < bottom and max(min(x, ex), left) < min(max(x, ex), right)
                assert not crosses, (points, name)
    edges = [(endpoint(points[0]), endpoint(points[-1])) for points in arrows]
    assert len(edges) == len(set(edges))
    return set(edges)


def _svg_atlas_graph(path):
    svg = ElementTree.parse(path).getroot()
    boxes = []
    for rect, label in zip(
        (rect for rect in svg.findall("{*}rect") if "rx" in rect.attrib),
        (label for label in svg.findall("{*}text") if label.get("text-anchor") == "middle"),
        strict=True,
    ):
        x, y, width, height = (int(rect.attrib[attr]) for attr in ("x", "y", "width", "height"))
        assert x <= float(label.attrib["x"]) <= x + width
        assert y <= int(label.attrib["y"]) <= y + height
        boxes.append(((x, y, x + width, y + height), label.text))
    arrows = [
        [(int(x), int(y)) for x, y in re.findall(r"[ML](\d+) (\d+)", edge.attrib["d"])]
        for edge in svg.findall("{*}path")
        if edge.get("marker-end") == "url(#arrow)"
    ]
    return boxes, _resolve_drawn_edges(boxes, arrows)


def _tex_atlas_graph(tex, key):
    body = tex.split(rf"\csname argeatlas{key}\endcsname", 1)[1].split(r"\end{picture}", 1)[0]
    height = int(re.search(r"\\begin\{picture\}\(\d+,(\d+)\)", body)[1])
    boxes = []
    for x, y, w, h, label in re.findall(
        r"\\put\((\d+),(\d+)\)\{\\framebox\((\d+),(\d+)\)\{([^}]+)\}", body,
    ):
        x, y, w, h = map(int, (x, y, w, h))
        label = label.replace(r'\"a', "\u00e4").replace(r'\"o', "\u00f6").replace(r'\"u', "\u00fc")
        boxes.append(((x, height - y - h, x + w, height - y), label))
    arrows, points = [], []
    for x, y, kind, dx, dy, length in re.findall(
        r"\\put\((\d+),(\d+)\)\{\\(line|vector)\((-?\d),(-?\d)\)\{(\d+)\}\}", body,
    ):
        x, y, dx, dy, length = map(int, (x, y, dx, dy, length))
        start = (x, height - y)
        if points:
            assert points[-1] == start
        else:
            points = [start]
        points.append((x + dx * length, height - y - dy * length))
        if kind == "vector":
            arrows.append(points)
            points = []
    assert not points
    return boxes, _resolve_drawn_edges(boxes, arrows)


def test_atlas_accents_match_in_svg_and_tex():
    tex = (CANONICAL / "band3/atlas_diagrams_v12.tex").read_text()
    for key, label in {
        "fnogno": "Regul\u00e4res Raster",
        "lno": "Kausalit\u00e4tstest",
        "pinn": "L\u00f6sungsfunktion u",
        "uqno": "L\u00f6sungsop. G",
    }.items():
        svg = ROOT / f"book/figures/band3/atlas/fig_III_08_atlas_{key}.svg"
        assert label in {node.text for node in ElementTree.parse(svg).findall("{*}text")}
        macro = tex.split(rf"\csname argeatlas{key}\endcsname", 1)[1].split(r"\end{picture}", 1)[0]
        escaped = label.replace("\u00e4", r'\"a').replace("\u00f6", r'\"o')
        assert "{" + escaped + "}" in macro


def test_astra_atlas_delta_draws_the_required_node_roles_and_edges():
    # Chains encode the expected architecture independently of the generator's graph inputs.
    expected = {
        "uno": (
            "Encodermerkmale|Verkleinerung|Grober Operator|Hochskalierung|Fusion (Concat)|Feiner Decoder",
            "Encodermerkmale|Feiner Encoder-Skip|Fusion (Concat)",
        ),
        "localno": (
            "Rastermerkmale|FFT|Modenmischung|iFFT|Addition|GELU",
            "Rastermerkmale|Lokalfilter 3x3|Addition",
            "Rastermerkmale|Skip 1x1|Addition",
        ),
        "fno": (
            "Geliftetes Feld v|FFT|Modenmischung R|iFFT|Addition|Aktivierung",
            "Geliftetes Feld v|Punktweise Wv|Addition",
        ),
        "codano": (
            "Publ.: Feldtokens|Q, K als Felder|L2 + Softmax|V-Summe mit A|Publ.: Ausgabefeld",
            "Publ.: Feldtokens|V als Felder|V-Summe mit A",
            "Lokal: Feldtokens|Q, K je Punkt|Punktprod. + Softmax|V-Summe mit A(x)|Lokal: Ausgabefeld",
            "Lokal: Feldtokens|V je Punkt|V-Summe mit A(x)",
        ),
        "uqno": (
            "Publ.: Eingabefeld|L\u00f6sungsop. G|Risikoband",
            "Publ.: Eingabefeld|Residualop. E|Risikoband",
            "Lokal: Eingabefeld|FNO-Rumpf|Mittel und Skala|Konformes Band",
        ),
        "deeponet": (
            "Eingabesensoren|Branch b|Skalarprodukt|Punktwert",
            "Abfragekoordinate|Trunk t|Skalarprodukt",
        ),
        "hno": (
            "Geliftetes Feld v|Toeplitz-Faltung|Addition|Aktivierung",
            "Geliftetes Feld v|Hankel-Randterm|Addition",
            "Geliftetes Feld v|Lokal Wv + b|Addition",
        ),
        "wlno": (
            "Geliftetes Feld v|IN + Laplace|Gewichtete Fusion|Addition|Ausgabefeld",
            "Geliftetes Feld v|IN + Wavelet|Gewichtete Fusion",
            "Geliftetes Feld v|Lokal Wloc v|Addition",
        ),
        "hybrid": (
            "Eingabe x|Physik P (aktiv)|Addition P + sR|Auswahl / Mischung|Ausgabefeld",
            "Eingabe x|Korrektur sR (aktiv)|Addition P + sR",
            "Eingabe x|Fallback bei Bedarf|Auswahl / Mischung",
            "Eingabe x|OOD / Gewicht|Auswahl / Mischung",
        ),
        "pinn": (
            "Ort und Zeit|Instanznetz|L\u00f6sungsfunktion u|Auswertung",
            "L\u00f6sungsfunktion u|u + Ableitungen (AD)|PDE-Residuum|Physikverlust",
            "PDE-Vorgabe|PDE-Residuum",
        ),
        "pino": (
            "PDE-Eingabefeld|Gelernter Operator|Vorhersagefeld|Abfragefeld",
            "Vorhersagefeld|Feld + Ableitungen|PDE-Residuum|Physikverlust",
            "PDE und Parameter|PDE-Residuum",
        ),
    }
    tex = (CANONICAL / "band3/atlas_diagrams_v12.tex").read_text()
    for key, chains in expected.items():
        labels = [chain.split("|") for chain in chains]
        required_nodes = {node for chain in labels for node in chain}
        required_edges = {edge for chain in labels for edge in zip(chain, chain[1:])}
        svg = ROOT / f"book/figures/band3/atlas/fig_III_08_atlas_{key}.svg"
        for boxes, edges in (_svg_atlas_graph(svg), _tex_atlas_graph(tex, key)):
            assert len(boxes) == len(required_nodes), key
            assert {label for _, label in boxes} == required_nodes, key
            missing = required_edges - edges
            unexpected = edges - required_edges
            assert not (missing or unexpected), (key, missing, unexpected)


def test_equilibrium_and_adaptive_steps_have_standalone_inputs(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    def read_pair(number):
        path, = (CANONICAL / "band1").glob(f"ch{number:02}_*.tex")
        extract_blind_algorithm_bundle(path, output_dir=tmp_path, root=ROOT)
        directory = tmp_path / path.stem
        spec = (directory / "algorithm_spec.md").read_text(encoding="ascii")
        prereqs = (directory / "prerequisites.md").read_text(encoding="ascii")
        for label in re.findall(r"\\(?:eqref|glref)\{(eq:I_\d+_\w+)\}", spec):
            assert prereqs.count(rf"\label{{{label}}}") == 1, label
        assert "Ausgabe" in spec
        return spec

    equilibrium = read_pair(4)
    for token in (r"\mathrm{tol}>0", r"K_{\max}", r"\hat a-a", r"\varepsilon", "unentschieden"):
        assert token in equilibrium
    explicit = read_pair(6)
    for token in (r"q=\hat p+1", r"E=0", r"\max(E,10^{-14})", "Hermite"):
        assert token in explicit
    implicit = read_pair(7)
    for token in (r"Z=Y+\Delta", r"\mat{M}^{-1}r(Z)", r"\le0{,}01", r"E^{-1/3}", "Nullpivot"):
        assert token in implicit


def test_convergence_bound_and_embedded_error_have_their_validity_ranges():
    def source(number):
        path, = (CANONICAL / "band1").glob(f"ch{number:02}_*.tex")
        return path.read_text(encoding="ascii")

    convergence = source(5).split(r"\label{satz:I_5_konvergenz}", 1)[1].split(r"\end{satzbox}", 1)[0]
    assert r"\le\min(\hstep_0,\hmax)" in convergence
    # The increment h**2 on y'=0 has local error h**3, with C=0.1 only for small h.
    c = Fraction(1, 10)
    assert c**3 <= c * c**2 and 1**3 > c * 1**2

    adaptive = source(6)
    nodes = (0, Fraction(1, 2), Fraction(3, 4), 1)
    weights = (Fraction(7, 24), Fraction(1, 4), Fraction(1, 3), Fraction(1, 8))
    defect = sum(w * t**2 for w, t in zip(weights, nodes)) - Fraction(1, 3)
    assert defect == Fraction(1, 24) and r"\hstep^3/24" in adaptive
    assert Fraction(1, 600) - Fraction(1, math.factorial(6)) == Fraction(1, 3600)
    assert r"\hstep^6/3600" in adaptive and r"\hstep^6/600" in adaptive
    # Static log-error model, without clipping. I converges, PI has a root below -1.
    k = Fraction(19, 10)
    assert abs(1 - k) < 1 and 2 - Fraction(11, 10) * k < 0
    assert r"P(-1)=-0{,}09" in adaptive


def test_bdf_and_transport_boundary_cases():
    stability, = (CANONICAL / "band1").glob("ch07_*.tex")
    bdf = stability.read_text(encoding="ascii")
    r = 1 + math.sqrt(2)
    assert math.isclose(r**2 / (1 + 2 * r), 1.0, rel_tol=1e-15)
    assert "doppelte Wurzel" in bdf and r"y_n=y_0+n d_0" in bdf

    transport, = (CANONICAL / "band1").glob("ch10_*.tex")
    pde = transport.read_text(encoding="ascii")
    # Alternating Fourier mode with a < 0 and |a| h / dx = 1/2.
    a, nu = -1, Fraction(1, 2)

    def gain(speed):
        return 1 - nu * (speed * nu - (-speed * nu)) / abs(a)

    assert gain(a) == Fraction(3, 2) and gain(abs(a)) == Fraction(1, 2)
    assert r"\tfrac{\abs{a}\CFL}{2}" in pde and r"\CFL(3-\CFL)/2\le1" in pde
    assert r"\alpha t\pi^4/(12L^2N^2)" in pde and r"0\le-\hstep\lambda_1\le2" in pde


def test_rattle_on_the_circle_matches_the_angle_map_and_indexed_grid(tmp_path):
    from argesim_benchmarks.solvers.dae import rattle_circle_step, solve_rattle_pendulum
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    ch, = (CANONICAL / "band1").glob("ch08_*.tex")
    extract_blind_algorithm_bundle(ch, output_dir=tmp_path, root=ROOT)
    bundle = tmp_path / ch.stem
    algorithm = (bundle / "algorithm_spec.md").read_text(encoding="ascii")
    theorem = (bundle / "prerequisites.md").read_text(encoding="ascii")
    for marker in (r"\statevec{a}=(0,-g_0)", r"s=k\hstep", r"10^{-12}\hstep", r"256\cdot2^{-52}"):
        assert marker in algorithm
    assert r"\arcsin(\hstep\nu)" in theorem and r"\dd\theta\wedge\dd\omega" in theorem
    sol = solve_rattle_pendulum(t_bound=10, step=0.01)
    assert len(sol.times) == 1001 and sol.times[-1] == 10
    assert all(0.009 < b - a < 0.011 for a, b in zip(sol.times, sol.times[1:]))
    for h in (0.04, -0.04):
        length, g, angle, omega = 1.2, 9.81, 0.6, -0.2
        q = (length * math.sin(angle), -length * math.cos(angle))
        v = (omega * -q[1], omega * q[0])
        pos, vel = rattle_circle_step(q, v, h, length=length, acceleration=(0, -g))
        half = omega - 0.5 * h * g * math.sin(angle) / length
        end = angle + math.asin(h * half)
        rate = half - 0.5 * h * g * math.sin(end) / length
        assert math.dist(pos, (length * math.sin(end), -length * math.cos(end))) < 1e-14
        assert math.dist(vel, (-rate * pos[1], rate * pos[0])) < 1e-13


def test_rattle_experiments_keep_their_own_time_and_residual_scale():
    from argesim_benchmarks.solvers.dae import solve_rattle_pendulum

    path, = (CANONICAL / "band2").glob("ch14_*.tex")
    chapter = path.read_text(encoding="ascii")
    assert r"\dd S=-p\transpose\dd q+P\transpose\dd Q" in chapter
    assert "zweier symplektischer Euler-Halbschritte" not in chapter
    rotor = chapter.split(r"\label{eq:II_4_rattle_v}", 1)[1].split(r"\end{enumerate}", 1)[0]
    assert r"z=\hstep\norm{\statevec{v}}/\ell" in rotor
    for steps in (10, 20):
        phase = steps * (math.asin(1 / steps) - 1 / steps)
        assert f"{phase:.8f}".replace(".", "{,}") in rotor
        assert f"n={steps}" in rotor

    result = solve_rattle_pendulum(t_bound=10.0, step=0.04)
    assert len(result.times) == 251
    energy = [0.5 * (vx**2 + vy**2) + 9.81 * y for _, y, vx, vy in result.differential]
    assert round(max(map(abs, energy)), 4) == 0.0579
    assert result.max_residual <= 4 * math.ulp(1.0)
    # The table records the observed run, not a platform-independent error bound.
    row, = (s for s in chapter.splitlines() if s.strip().startswith(r"\texttt{RATTLE} (symplektisch, nativ)"))
    for number in (r"2{,}22\cdot 10^{-16}", r"4{,}44\cdot 10^{-16}", r"5{,}79\cdot 10^{-2}"):
        assert number in row


def test_qss_sweep_separates_event_growth_from_error_reduction():
    chapter, = (CANONICAL / "band2").glob("ch17_*.tex")
    table = chapter.read_text(encoding="ascii").split(
        r"\label{tab:II_7_me08_sweep}", 1
    )[1].split(r"\bottomrule", 1)[0]
    manifest = ROOT / "book/figures/band2/me08_v11_plot_manifest.json"
    data = json.loads(manifest.read_text(encoding="ascii"))["sweep"]["corrected"]
    series = [data[f"qss{order}"] for order in range(1, 4)]
    ratios = [v[-1]["events"] / v[0]["events"] for v in series]
    ratios.extend(v[0]["abs_err"] / v[-1]["abs_err"] for v in series)
    for name, numbers, places in (
        ("Quot.", ratios, 2),
        ("Exponent", [math.log(r, 64) for r in ratios], 4),
    ):
        row, = (line for line in table.splitlines() if name in line and "&" in line)
        cells = [v.strip().strip("$") for v in row.split("\\\\")[0].split("&")[1:]]
        assert cells == [format(v, f".{places}f").replace(".", "{,}") for v in numbers]


def test_qss_truncation_and_two_edge_rule_are_available_to_the_reader(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    explicit, = (CANONICAL / "band2").glob("ch17_*.tex")
    implicit, = (CANONICAL / "band2").glob("ch18_*.tex")
    for chapter in (explicit, implicit):
        extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
    text = explicit.read_text(encoding="ascii")
    assert r"\statevec{R}_p(s)" in text and r"r=-s^2" in text
    spec = (tmp_path / explicit.stem / "algorithm_spec.md").read_text(encoding="ascii")
    assert r"q_{i,m}\leftarrow x_{i,m}" in spec and "[0:p-1]" not in spec
    prereq = (tmp_path / implicit.stem / "prerequisites.md").read_text(encoding="ascii")
    for token in (r"\label{satz:II_8_capture}", r"D_i(z,s)", r"D_i(X\pm\Delta,0)"):
        assert token in prereq
    derivation = implicit.read_text(encoding="ascii")
    assert r"d=a^2X+a u_{i,0}+u_{i,1}" in derivation
    assert r"-16+8aH+(\abs{d}/\dq_i-a^2)H^2" in derivation


def test_sine_amplitudes_and_orthonormal_coefficients_have_distinct_norms():
    chapter, = (CANONICAL / "band3").glob("ch30_*.tex")
    text = chapter.read_text(encoding="ascii")
    theorem = text.split(r"\label{satz:III_8_parseval}", 1)[1].split(r"\end{satzbox}", 1)[0]
    assert r"\sqrt{2/L}\sin(k\pi x/L)" in theorem and r"\sum_{k\notin I_K}" in theorem
    key = (CANONICAL / "appendices/appE_band3_loesungen.tex").read_text(encoding="ascii")
    answer = key.split(r"\label{sol:III_8_2}", 1)[1].split(r"\subsection", 1)[0]
    assert r"\normt{a}{2}^2=E_{\mathrm{ges}}/2" in answer
    # Integrate the square of the tent 2*min(x, 1-x) over both halves.
    norm_squared = 2 * 4 * Fraction(1, 2)**3 / 3
    assert 2 * norm_squared == Fraction(2, 3)
    retained = sum((8 / (math.pi * k)**2)**2 / 2 for k in (1, 3))
    relative = math.sqrt(1 - retained / norm_squared)
    assert round(relative, 6) == 0.047944 and r"0{,}047944" in answer


def test_strang_coupling_uses_the_cubic_local_error_and_the_zero_frequency_limit():
    chapter, = (CANONICAL / "band3").glob("ch30_*.tex")
    text = chapter.read_text(encoding="ascii")
    key = (CANONICAL / "appendices/appE_band3_loesungen.tex").read_text(encoding="ascii")
    answer = key.split(r"\label{sol:III_8_3}", 1)[1].split(r"\subsection", 1)[0]
    task = text.split(r"\label{ex:III_8_3}", 1)[1].split(r"\end{aufgabe}", 1)[0]
    assert r"\bigO(T^3[\mat{D},\mat{K}])" not in "".join(task.split())
    assert r"-\frac{[D,[D,K]]}{24}+\frac{[K,[K,D]]}{12}" in text
    assert r"\sinh(\omega T)/\omega" in text and "Grenzwert $T$" in text
    assert r"-T^3\kappa\lambda^2(d_v-d_u)^2/24" in answer
    lam, kappa = 2 * math.pi**2, 1.25
    delta = lam * (0.06 - 0.03) / 2
    omega = math.hypot(delta, kappa)
    for t in (0.4, 0.002, 0.001):
        damping = math.exp(-t * (kappa + lam * (0.06 + 0.03) / 2))
        exact = damping * kappa * math.sinh(omega * t) / omega
        split = damping * math.sinh(kappa * t)
        if t == 0.4:
            assert round(exact, 7) == 0.2220552 and round(split, 7) == 0.2215453
        else:
            assert math.isclose((split - exact) / t**3, -kappa * delta**2 / 6, rel_tol=0.005)


def test_kalman_innovation_covariance_and_state_update_are_available(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    chapter, = (CANONICAL / "band3").glob("ch32_*.tex")
    extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
    prereq = (tmp_path / chapter.stem / "prerequisites.md").read_text(encoding="ascii")
    for label in ("kf_predict", "kf_update", "joseph"):
        assert prereq.count(r"\label{eq:III_10_" + label + "}") == 1
    assert r"\statevec{w}_j\statevec{v}_k\transpose" in prereq
    # Correlation changes both the gain and the error variance.
    gain = Fraction(1 + 1, 1 + 4 + 2)
    assert gain == Fraction(2, 7)
    assert (1 - 2*gain)**2 + 3*gain**2 == Fraction(3, 7) < Fraction(12, 25)


def test_kalman_steady_state_distinguishes_prior_and_posterior():
    from argesim_benchmarks.solvers.control.estimators import KalmanFilter

    q, r = 0.09, 0.16
    prior = (q + math.sqrt(q*q + 4*q*r)) / 2
    gain = prior / (prior + r)
    posterior = (1 - gain)**2 * prior + gain**2 * r
    assert math.isclose(posterior + q, prior)
    for start in (0.0, 1.0, 1e8):
        kf = KalmanFilter([[1.0]], None, [[1.0]], [[q]], [[r]], p0=[[start]])
        for _ in range(60):
            kf.predict()
            predicted = kf.p[0, 0]
            kf.update(0.0)
        assert math.isclose(predicted, prior) and math.isclose(kf.p[0, 0], posterior)
    chapter, = (CANONICAL / "band3").glob("ch32_*.tex")
    question = chapter.read_text(encoding="ascii").split(r"\label{ex:III_10_3}", 1)[1]
    assert all(mark in question.split(r"\end{aufgabe}", 1)[0] for mark in (r"p^-_\infty", r"p^+_\infty"))
    key = (CANONICAL / "appendices/appE_band3_loesungen.tex").read_text(encoding="ascii")
    answer = key.split(r"\label{sol:III_10_3}", 1)[1].split(r"\subsection", 1)[0]
    assert all(f"{x:.6f}".replace(".", "{,}") in answer for x in (prior, gain, posterior))


def test_crane_static_load_target_uses_the_matching_equilibrium():
    from argesim_benchmarks.models.c13_crane import c13_linear_rhs, c13_nonlinear_rhs
    from argesim_benchmarks.solvers.control.crane_c13 import C13OffsetFreeMPC

    ctrl = C13OffsetFreeMPC(track_load=True)
    state, command = ctrl.steady_state_targets(3.0, -40.0)
    z = -40 / 981
    assert math.isclose(state[0], 3 - 5*z) and math.isclose(command[0], 40)
    lin = c13_linear_rhs(fc_desired=40.0, fd=-40.0)
    full = c13_nonlinear_rhs(fc_desired=40.0, fd=-40.0)
    assert max(map(abs, lin(0.0, state))) < 1e-10
    angle = math.atan(z)
    cart = 3 - 5*math.sin(angle)
    assert max(map(abs, full(0.0, (cart, 0, angle, 0, 40)))) < 1e-12
    assert max(map(abs, full(0.0, (3 - 5*math.sin(z), 0, z, 0, 40)))) > 1e-3
    key = (CANONICAL / "appendices/appE_band3_loesungen.tex").read_text(encoding="ascii")
    answer = key.split(r"\label{sol:III_11_3}", 1)[1].split(r"\subsection", 1)[0]
    assert r"\arctan z" in answer
    for target in (state[0], cart):
        assert f"{target:.6f}".replace(".", "{,}") in answer


def test_offset_free_control_needs_a_closed_loop_condition_and_the_previous_input(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    chapter, = (CANONICAL / "band3").glob("ch33_*.tex")
    text = chapter.read_text(encoding="ascii")
    proof = text.split(r"\label{satz:III_11_offset_free}", 1)[1].split(r"\end{proof}", 1)[0]
    assert r"\rho(M)<1" in proof and r"\eta=-K_x\xi-K_u\eta" in proof
    assert r"\Delta\ctrlu_{\min}<\zero<\Delta\ctrlu_{\max}" in proof
    assert r"\pterm\succeq\zero" in text
    extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
    prereq = (tmp_path / chapter.stem / "prerequisites.md").read_text(encoding="ascii")
    for label in ("stacked", "mpc_qp", "target_calc", "augmented", "condensed_qp"):
        assert prereq.count(r"\label{eq:III_11_" + label + "}") == 1


def test_radau_decoupling_requires_a_common_stage_jacobian():
    from labs.core_bachelor.experiments.beispiele.radau_iia import A

    # A and diag(J_i) must commute if they share an eigenbasis.
    def commutator(jacobians):
        return [
            A[i][j] * (jacobians[j] - jacobians[i])
            for i in range(3)
            for j in range(3)
        ]

    assert not any(commutator([4, 4, 4]))
    assert any(commutator([2, 4, 6]))  # y'=y^2 at trial stages 1, 2, 3
    chapter = next((CANONICAL / "band2").glob("ch13_*.tex")).read_text(encoding="ascii")
    section = chapter.split(r"\label{subsec:II_3_radau}", 1)[1].split(r"\subsection", 1)[0]
    assert "dieselbe reelle Jacobi-Matrix" in section
    assert "Im vollen Newton-Verfahren" in section
    assert "komplexe Eigenzerlegung" in section and "durch Konjugation" in section
    assert "jeder Newton-Schritt" not in section


def test_zou_he_reconstruction_follows_pull_before_collision_inside_cell():
    kernel = (ROOT / "argesim_benchmarks/kernels/cavity_d2q9.cpp").read_text(encoding="ascii")
    step = kernel.split("void step_d2q9(", 1)[1].split("void compute_diagnostics", 1)[0]
    assert step.count("for (int x = 0; x < n; ++x)") == 1
    assert step.index("src.get(sx, sy, k)") < step.index("if (y == n - 1 && x > 0 && x < n - 1)")
    assert step.index("f[7] = f[5]") < step.index("else if (y == n - 1") < step.index("bgk_collide(")
    assert step.index("bgk_collide(") < step.index("dst.set(x, y, k")
    chapter = next((CANONICAL / "band2").glob("ch21_*.tex")).read_text(encoding="ascii")
    section = chapter.split(r"\label{sec:II_11_algorithmus}", 1)[1].split(r"\section", 1)[0]
    assert "fpost - lid_corr" in section
    assert "oberen Rand ohne die Ecken nach Zou-He" in section
    assert "in derselben Zellschleife nach dem Pull-Streaming und vor der Kollision" in section
    assert "gesonderte Zou-He-Schleife" not in chapter


def test_wave_panel_identifies_saturation_and_discrete_minimum():
    from argesim_benchmarks.pde import wave_1d_ivp
    from argesim_benchmarks.solvers import rk4

    n = 100
    dx = 1.0 / (n + 1)
    u = tuple(math.exp(-150.0 * ((i+1)*dx - 0.5)**2) for i in range(n))
    ivp = wave_1d_ivp(u, (0.0,)*n, 1.0, wave_speed=1.0, length=1.0)
    wave = rk4(ivp, 0.004)
    samples = [(value, t) for t, state in zip(wave.times, wave.states) for value in state[:n]]
    low, when = min(samples)
    assert len(samples) == 25100 and sum(v < -0.6 for v, _ in samples) == 174
    assert (round(low, 3), when) == (-0.993, 1.0)
    generator = (ROOT / "book/figures/band1/generate_band1_figures.py").read_text()
    assert "vmin=-0.6" in generator.split("def build_fig_10(", 1)[1]
    chapter = next((CANONICAL / "band1").glob("ch10_*.tex")).read_text(encoding="ascii")
    caption, = [line for line in chapter.splitlines() if "fig_I_10_pde_mol_paradigms.pdf" in line]
    assert "unter $-0{,}6$ in derselben Randfarbe" in caption
    assert r"Minimum liegt bei etwa $-0{,}993$ ($t=1\,\unit{s}$)" in caption


def test_liqss_update_includes_fresh_dynamics_and_carried_reference(tmp_path):
    from argesim_benchmarks import InitialValueProblem, liqss1
    from argesim_benchmarks.solvers.advanced_qss import _boundary_time
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    # Both functions agree in value and derivative at q=2, not at q_new=1.
    for b, times in ((0.0, (0.0, 1.0, 1.25)), (1.0, (0.0, 1.25))):
        ivp = InitialValueProblem(
            lambda t, z, b=b: (-z[0] + b*(z[0] - 2)**2,),
            0.0, (2.0,), 1.25, autonomous=True,
        )
        trajectory = liqss1(
            ivp, 1.0, max_events=5,
            jacobian=lambda t, z, b=b: ((-1.0 + 2*b*(z[0] - 2),),),
        )
        assert trajectory.times == times
    assert [_boundary_time([2.0, -1.0], [ref], 1.0, 2.0)
            for ref in (1.5, 2.0, 1.0, 0.9)] == [1.5, 1.0, 0.0, 0.0]

    chapter, = (CANONICAL / "band2").glob("ch18_*.tex")
    extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
    spec = (tmp_path / chapter.stem / "algorithm_spec.md").read_text(encoding="ascii")
    prereq = (tmp_path / chapter.stem / "prerequisites.md").read_text(encoding="ascii")
    assert r"Ereigniszeit $t$" in spec and r"Polynome $x_i,q_i,q_i^-$" in spec
    assert spec.count(r"\mathcal{L}(t,q)") == 3
    assert r"x_{i,k+1}=r_{i,k}/(k+1)" in spec
    assert r"Behalte sonst $q_i$ und $q_i^-$" in spec
    assert "Wartezeit null" in prereq and "dimensionslos" in prereq
    assert "ohne Zwischenrundung" in prereq and "ankommenden Segments" in prereq


def test_index_one_switch_checks_rates_and_prescribed_storage_state(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    # No impulse, no reset, y_minus=1, U_plus=3, y'=z, g=y+z-U.
    triples = ((1, 2, 2), (1, 2, 0), (2, 1, 1))
    checks = [(y + z - 3, rate - z, y - 1) for y, z, rate in triples]
    assert checks == [(0, 0, 0), (0, -2, 0), (0, 0, 1)]
    chapter, = CANONICAL.glob("band1/ch02_*.tex")
    extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
    spec = (tmp_path / chapter.stem / "algorithm_spec.md").read_text(encoding="ascii")
    assert "ohne Impuls und ohne Reset" in spec and r"y^+=y^-" in spec
    assert "Anfangs- oder Resetvorgabe" in spec and r"\tdot{y}-F" in spec
    assert "Konsistenz- oder Sprungbedingungen" in spec


def test_binary64_iqi_order_and_nonlinear_iteration_budget(tmp_path):
    from argesim_benchmarks.solvers.roots import IntegrationError, brentq
    from tools.review_workflows.w04_algorithm_reconstruction import (
        extract_blind_algorithm_bundle,
    )

    for budget, count in ((7, 9), (8, 10), (100, 39)):
        calls = []

        def nonlinear(x):
            calls.append(x)
            return x*x - 10.0

        try:
            root = brentq(nonlinear, 0.0, 4.0, tol=1e-12, maxiter=budget)
        except IntegrationError as error:
            assert budget in (7, 8) and "maxiter" in str(error)
        else:
            assert budget == 100 and abs(root - math.sqrt(10.0)) <= 1e-12
        assert calls[4] == 3.164629223849614 and len(calls) == count

    for pattern in ("band1/ch03_*.tex", "band2/ch15_*.tex"):
        chapter, = CANONICAL.glob(pattern)
        extract_blind_algorithm_bundle(chapter, output_dir=tmp_path, root=ROOT)
        spec = (tmp_path / chapter.stem / "algorithm_spec.md").read_text(encoding="ascii")
        assert r"$(t\cdot(y/(x-y)))\cdot(z/(x-z))$" in spec
        assert "zuerst den $a$- und den $b$-Term, dann den $c$-Term" in spec
        assert "Runde nach jeder einzelnen Operation" in spec



def test_atlas_codano_softmax_label_has_room_inside_svg_frame():
    atlas = ROOT / "book/figures/band3/atlas"
    nodes = list(ElementTree.parse(atlas / "fig_III_08_atlas_codano.svg").getroot())
    (label,) = (node for node in nodes if node.text == "Punktprod. + Softmax")
    box = nodes[nodes.index(label) - 1]
    assert box.tag.endswith("}rect")
    width = float(box.attrib["width"])
    assert float(label.attrib["x"]) == float(box.attrib["x"]) + width / 2
    assert label.attrib["text-anchor"] == "middle"
    # DejaVu Sans regular, shaped advance 22606 units at 2048 units per em.
    # Allow at least two units of margin on each side inside the stroke.
    size = float(label.attrib["font-size"])
    stroke = float(box.get("stroke-width", "1"))
    assert size >= 10
    assert size * 22606 / 2048 + 4 <= width - stroke


def test_m3_weak_scaling_drop_uses_the_two_process_baseline():
    data = ROOT / "docs/quality/grand_revision/traceability/data"
    study = json.loads((data / "m3_perf_scaling_study.json").read_bytes())
    suite = study["benchmarks"]["cp1_cp2_worker_scaling"]
    series = suite["cp2_weak_scaling_process"]["points"]
    two, four = (next(v for v in series if v["workers"] == p) for p in (2, 4))
    assert two["serial_seconds"] == four["serial_seconds"]
    # Weak scaling efficiency is T(1)/T(p). The serial time cancels.
    drop = 1 - two["parallel_seconds"] / four["parallel_seconds"]
    assert round(100 * drop, 2) == 44.84
    chapter = next((CANONICAL / "band2").glob("ch22_*.tex")).read_text(encoding="ascii")
    section = chapter.split(r"\label{tab:II_12_m3_scaling}", 1)[1].split(r"\subsection", 1)[0]
    row = next(s for s in section.splitlines() if s.startswith("CP2 Weak") and "$4$" in s)
    assert "SMT" in row and "Halbierung" not in row
    assert r"relativ um rund $44{,}84\,\%$" in section


def _solution_part(filename, key):
    text = (CANONICAL / "appendices" / filename).read_text(encoding="ascii")
    return text.split(r"\label{sol:" + key + "}", 1)[1].split(r"\label{sol:", 1)[0]


def test_conditioning_example_uses_the_unrounded_input_perturbation():
    text = next((CANONICAL / "band1").glob("ch03_*.tex")).read_text(encoding="ascii")
    gain = Fraction("0.2") / (Fraction("0.002") / Fraction("2.01"))
    assert gain == 201
    assert r"0{,}2/(0{,}002/2{,}01)=201" in text


def test_zeno_time_rounds_after_the_geometric_sum():
    text = next((CANONICAL / "band1").glob("ch09_*.tex")).read_text(encoding="ascii")
    example = text.split(r"\label{bsp:I_9_filippov_zeno}", 1)[1].split(r"\end{rechenbeispiel}", 1)[0]
    factor = Fraction(185, 15)
    assert round(math.sqrt(4 / 9.81) * factor, 9) == 7.875460567
    assert round(0.638550857 * factor, 9) == 7.875460570
    assert r"\sqrt{4/9{,}81}\cdot\frac{1{,}85}{0{,}15}" in example
    assert r"\approx 7{,}875460567" in example


def test_pi_retry_uses_the_controller_values_before_rounding():
    part = _solution_part("appE_band2_p1_loesungen.tex", "II_2_2")
    retry = 0.18 * 3.2 ** (-1 / 5)
    factor = 0.9 * 0.25 ** (-0.7 / 5) * 0.5 ** (0.4 / 5)
    assert round(retry * factor, 6) == 0.147466
    assert round(round(retry, 6) * round(factor, 6), 6) == 0.147465
    assert r"0{,}18\unit{s} \cdot 3{,}2^{-1/5}" in part
    assert r"\hstep_{\mathrm{neu}}\cdot\mathrm{factor} \approx 0{,}147466" in part


def test_ball_crossing_distinguishes_the_exact_root_from_brent_tolerance():
    from argesim_benchmarks.solvers.roots import brentq

    part = _solution_part("appE_band2_p1_loesungen.tex", "II_5_1")
    root = brentq(lambda t: t - t * t, 0.5, 1.25)
    assert abs(root - 1) <= 1e-12
    assert r"analytisch $t_*=1\unit{s}$" in part
    assert r"Standardtoleranz $10^{-12}\unit{s}$" in part
    assert r"\texttt{brentq} den Treffer exakt" not in part


def test_cmb_example_conditions_the_reply_on_the_message_trace():
    part = _solution_part("appE_band2_loesungen.tex", "II_10_1")
    first = (min(0, 3) + 2, min(0, 7) + 4)
    assert first == (2, 4)
    bound = first[1] + 2
    assert min(bound, 7) + 4 == 10
    assert min(bound, 3 + 2) + 4 == 9
    assert "ohne weitere Nutzmeldungen" in part and "angegebenen Reihenfolge" in part
    assert r"\min(6, 7) + 4 = 10" in part


def test_time_warp_example_uses_the_full_cut_key_and_delivery_state():
    part = _solution_part("appE_band2_loesungen.tex", "II_10_2")
    assert r'sp\"aterem Ereignisschl\"ussel' in part
    assert r"Straggler verarbeitet hat, gilt $\LVT_1=60$" in part
    assert r"pending\_anti" in part and "schon verarbeitet" in part
    assert r'bis vor dieses Ereignis zur\"uckrollen' in part
    assert r"95\} = 50" in part


def test_amdahl_zero_share_and_aggregate_slowdown():
    text = next((CANONICAL / "band2").glob("ch22_*.tex")).read_text(encoding="ascii")
    for p in (1, 2, 4, 8):
        for share in (Fraction(0), Fraction(1, 10), Fraction(1)):
            for extra in (0, Fraction(1, 10), 1):
                speed = 1 / (share + (1 - share) / p + extra)
                assert speed <= p
                if share:
                    assert speed <= 1 / share
    assert r"T_{\mathrm{ovh}}(p)\ge 0" in text and r"\le p$ auch bei $f_s=0$" in text
    assert r'$f_s>0$ gilt zus\"atzlich $S_{\mathrm{Amdahl}}(p)\le 1/f_s$' in text
    assert "Jeder eingesetzte Worker" not in text
    exercise = text.split(r"\label{ex:II_12_2}", 1)[1].split(r"\end{aufgabe}", 1)[0]
    assert "allein aus den Zeiten entscheiden" in exercise and "serielle Schwelle" not in exercise


def test_c05_step_count_uses_stability_radii_inside_the_ceiling():
    chapter = next((CANONICAL / "band3").glob("ch24_*.tex")).read_text(encoding="ascii")
    part = _solution_part("appE_band3_p1_loesungen.tex", "III_2_1")
    t = Fraction("3.5")
    scaled = t * 2_700_000
    assert [math.ceil(scaled / x) for x in (2, Fraction("3.306568"))] == [4_725_000, 2_857_949]
    rounded = (Fraction("7.4074e-7"), Fraction("1.224655e-6"))
    assert [math.ceil(t / h) for h in rounded] == [4_725_005, 2_857_948]
    assert r"10^6) \approx 1{,}22465" in chapter
    assert r"\lceil T\abs{\lambda_1}/2 \rceil = 4\,725\,000" in part
    assert r"\lceil T\abs{\lambda_1}/x_5 \rceil = 2\,857\,949" in part


def test_arx_rollout_keeps_the_fitted_coefficients():
    part = _solution_part("appE_band3_loesungen.tex", "III_7_1")
    a, b = Fraction(161, 173), Fraction(923, 1730)
    state = 0
    values = []
    for u in (1, 1, 2):
        state = a * state + b * u
        values.append(f"{float(state):.6f}".replace(".", "{,}"))
    assert all(r"\approx " + value in part for value in values)
    assert r"a_1\hat{y}_1 + b_0" in part and r"a_1\hat{y}_2 + 2b_0" in part


def test_crane_position_uses_the_unrounded_equilibrium_angle():
    part = _solution_part("appE_band3_loesungen.tex", "III_11_1")
    angle = -60 / (80 * 9.81)
    assert round(5 + 4 * math.sin(angle), 6) == 4.694487
    assert round(5 + 4 * math.sin(round(angle, 6)), 6) == 4.694486
    assert r"\sin(\swayalpha_{\mathrm{ss}}) \approx 4{,}694487" in part


def test_time_warp_cancellation_preserves_the_clock_at_delivery():
    part = _solution_part("appE_band2_loesungen.tex", "II_10_2")
    clocks = []
    for order in (("anti", 77), (77, "anti")):
        clock = 75
        queued = {77, 80}
        for event in order:
            if event == "anti":
                queued.remove(80)
                clocks.append(clock)
            else:
                assert event == min(queued)
                queued.remove(event)
                clock = event
        assert not queued
    assert clocks == [75, 77]
    assert r'Die lokale Uhr beh\"alt dabei ihren aktuellen Wert' in part
    assert r"Ohne Zwischenschritt auf LP~2 bleibt $\LVT_2=75$" in part
    assert r'bei $77$, bleibt die Uhr beim L\"oschen auf $77$' in part
    assert r'vor dem letzten verarbeiteten Schl\"ussel' in part
    assert "bereits die Ankunft von $m_b$ einen Rollback" in part
    assert "Unmittelbar nach Verarbeitung des Stragglers" in part
    assert "noch vor weiteren Schritten auf LP~0 und LP~2" in part
    assert min(50, 60, 75, 77, 80, 95) == 50


def test_rattle_rest_state_and_turning_points_are_valid_inputs_for_the_next_step():
    from argesim_benchmarks.solvers.dae import rattle_circle_step, solve_rattle_pendulum

    length = 49 / 64
    q0, v0 = (0.0, -length), (0.0, 0.0)
    rest = solve_rattle_pendulum(
        initial_position=q0, initial_velocity=v0, length=length, gravity=2.0, t_bound=4.0, step=1.0
    )
    assert rest.times == (0.0, 1.0, 2.0, 3.0, 4.0)
    assert all(state == (*q0, *v0) for state in rest.differential)
    # Choose the initial kick so that the terminal angular velocity is zero.
    for cosine, sine, norm in ((3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13)):
        for h in (1.0, -0.25):
            for m in range(1, 21):
                unit = m / 64
                r = unit * cosine * norm
                q = (r, 0.0)
                v = (0.0, unit * (cosine + norm) * sine / h)
                gravity = 2 * unit * norm * sine / h**2
                kwargs = dict(acceleration=(0.0, -gravity), length=r)
                end, speed = rattle_circle_step(q, v, h, **kwargs)
                target = (r * cosine / norm, r * sine / norm)
                assert math.dist(target, end) < 1e-13 * r
                assert math.hypot(*speed) < 1e-13 * math.hypot(*v)
                start, velocity = rattle_circle_step(end, speed, -h, **kwargs)
                assert math.dist(start, q) < 1e-12 * r
                assert math.dist(velocity, v) < 1e-12 * math.hypot(*v)


def test_rattle_projection_near_turns_does_not_weaken_initial_tangency():
    from unittest import TestCase

    from argesim_benchmarks.solvers.dae import rattle_circle_step

    for length in (49 / 64, 1.0, 2.1):
        for theta in (0.1, 0.4, 1.0, 1.3):
            q = (length * math.sin(theta), -length * math.cos(theta), 0.0)
            v = (0.0, 0.0, 0.0)
            args = dict(length=length, acceleration=(0.0, -9.81, 0.0))
            before = rattle_circle_step(q, v, -0.01, **args)
            turn = rattle_circle_step(*before, 0.01, **args)
            assert math.dist(turn[0], q) < 1e-13 and math.dist(turn[1], v) < 1e-12
            rattle_circle_step(*turn, 0.01, **args)
    for radial in (1.0, 2.0**-200, 2.0**-400):
        with TestCase().assertRaisesRegex(ValueError, "tangent"):
            rattle_circle_step((1.0, 0.0), (radial, 0.0), 0.01)


def test_rattle_speed_overflow_cannot_turn_the_tangency_check_into_infinity():
    from unittest import TestCase

    from argesim_benchmarks.solvers.dae import rattle_circle_step

    assert math.isinf(math.hypot(1.5e308, 1.5e308))
    for h in (1e-310, 1e-311, 1e-312):
        with TestCase().assertRaisesRegex(ValueError, "tangent"):
            rattle_circle_step((1.0, 0.0), (1.5e308, 1.5e308), h, acceleration=(0.0, 0.0))


def test_rattle_proof_and_algorithm_distinguish_trial_and_final_scales(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import extract_blind_algorithm_bundle

    path, = (CANONICAL / "band1").glob("ch08_*.tex")
    extract_blind_algorithm_bundle(path, output_dir=tmp_path, root=ROOT)
    spec = (tmp_path / path.stem / "algorithm_spec.md").read_text(encoding="ascii")
    assert r"\epsilon\max(\norm{\statevec{w}},\norm{V})" in spec
    assert r"V_j=-\sum_{i\ne j}(Q_i/Q_j)V_i" in spec
    text = path.read_text(encoding="ascii")
    assert r"C T\exp(LT)\hstep^2" in text
    assert r"\arctan(z)=z-z^3/3" in text and r"z=\omega_0\hstep" in text
    assert r"64\,\macheps\ell/\hstep" in text
    assert "ohne exakte Konservierung von $E$" in text
    solver = (ROOT / "argesim_benchmarks/solvers/dae.py").read_bytes()
    with ZipFile(ROOT / "docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip") as archive:
        copies = [f for f in archive.namelist() if f.endswith("/argesim_benchmarks/solvers/dae.py")]
        assert len(copies) == 4 and all(archive.read(f) == solver for f in copies)


def test_rattle_multiplier_away_from_circle_and_cotangent_proof():
    path, = (CANONICAL / "band2").glob("ch14_*.tex")
    text = path.read_text(encoding="ascii")
    acceleration = text.split(r"\label{eq:II_4_pendel_acc}")[0].split(r"\tddot{g}")[-1]
    assert r"}{\statevec{q}\transpose\statevec{q}}" in acceleration
    assert r"\dd^2\widehat S=0" in text and r"U=U(u,\pi)" in text
    # q=(2,0), v=(0,1), vertical acceleration, length 1.
    assert 1 - 4 * Fraction(1, 4) == 0 and 1 - 4 * Fraction(1, 1) != 0


def test_embedded_pair_uses_the_local_solution_from_the_current_iterate():
    path, = (CANONICAL / "band1").glob("ch06_*.tex")
    pair = path.read_text(encoding="ascii").split(r"\label{sec:I_6_eingebettet}")[1].split(
        r"\label{def:I_6_fsal}")[0]
    # Heun/Euler for y' = -y. The current iterate is 1, the global solution is 0.
    # Both global errors contain the same propagated offset -exp(-h).
    for h in (1 / 8, 1 / 16, 1 / 32):
        low, high, local = 1 - h, 1 - h + h**2 / 2, math.exp(-h)
        assert 0 < high - local <= h**3 / 6 and 0 < local - low <= h**2 / 2
        assert min(low, high) > 0.8
        assert (local - low) - (local - high) == high - low == h**2 / 2
    assert r"\statevec{z}(t_n)=\statevec{y}_n" in pair
    assert r"\statevec{z}_*=\statevec{z}(t_n+\hstep)" in pair
    assert pair.count(r"\statevec{z}_* - \statevec{y}_{n+1}") == 2
    assert r"\statevec{z}_* - \hat{\statevec{y}}_{n+1}" in pair
    assert r"\statevec{y}(t_n+\hstep) -" not in pair
    assert r"\statevec{\delta}_{n+1} &= \statevec{y}_{n+1} - \hat{\statevec{y}}_{n+1}" in pair
    orders, conclusion = pair.split(r"\label{eq:I_6_delta}")
    assert r"\statevec{f}\in C^p" in orders
    assert r"\bigO(\hstep^{p+1})$ bzw.\ $\bigO(\hstep^{\hat p+1})" in orders
    assert "aufgelaufenen Fehler nicht" in conclusion
    assert r"Wert $\statevec{y}_{n+1}$ der h\"oheren Ordnung $p$" in conclusion


def test_rk_stage_bound_fixes_the_cap_before_closing_induction():
    path, = (CANONICAL / "band1").glob("ch06_*.tex")
    proof = path.read_text(encoding="ascii").split(r"\label{satz:I_6_ordnung}")[1].split(
        r"\label{sec:I_6_eingebettet}")[0]
    assert (proof.index(r"0<\hmax\le T") < proof.index(r"0<\hstep\le\hmax")
            < proof.index(r"CT\exp(L_\Phi T)\hstep^p\le\rho/2"))
    assert r"\hstep\max_i\abs{c_i}\le\delta" in proof
    assert r"\int_0^{t_{n+1}-\tzero}\exp(L_\Phi r)\,\mathrm{d}r\le T\exp(L_\Phi T)" in proof
    assert r"L_\Phi=0" in proof and "genau diese obere Schranke" not in proof


def test_verlet_quadratic_energy_from_kick_drift_kick():
    path, = (CANONICAL / "band1").glob("ch05_*.tex")
    summary = path.read_text(encoding="ascii").split(r"\label{sec:I_5_abschluss}")[1].split(
        r"\end{merksatz}")[0].rsplit(r"\begin{merksatz}", 1)[1]
    # u = omega*q. Test the invariant on both axes and their sum (cross term).
    for s in (Fraction(1, 5), Fraction(3, 2), Fraction(199, 100)):
        a, b = 1 - s**2 / 2, 1 - s**2 / 4
        for u, v in ((1, 0), (0, 1), (1, 1)):
            half = v - s * u / 2
            x = u + s * half
            y = half - s * x / 2
            assert (x, y) == (a * u + s * v, a * v - s * b * u)
            assert b * x**2 + y**2 == b * u**2 + v**2
    for term in (r"s=\hstep\angfreq\in(0,2)", "a=1-s^2/2", "b=1-s^2/4", "(au+sv,av-sbu)",
                 "a^2+s^2b=1", r"\tilde H_{\hstep}=\tfrac{m}{2}(bu^2+v^2)"):
        assert term in summary
    assert "oben hergeleitete" not in summary


def test_bs32_blind_spot_distinguishes_the_signed_correction_from_its_magnitude():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.embedded23 import _rk23_trial

    path, = (CANONICAL / "band1").glob("ch06_*.tex")
    chapter = path.read_text(encoding="ascii")
    before, after = chapter.split(r"\label{eq:I_6_bs32_blindspot}")
    example = before.rsplit(r"R_2(z) = 1", 1)[1]
    caption = after.split("fig_I_06a_stage_dag_blindspot_v11.pdf}", 1)[1].split(
        "{fig:I_06a_stage_dag_v11}", 1)[0]
    # At z = -1 both signs give zero. Probe either side and reverse the input too.
    for z, delta in ((Fraction(-1, 2), Fraction(1, 768)), (-1, 0), (-2, Fraction(-1, 6))):
        for start in (1, -3):
            problem = InitialValueProblem(lambda t, y: (float(z) * y[0],), 0.0, (float(start),), 1.0)
            high, low, _ = _rk23_trial(problem, 0.0, (float(start),), 1.0, (float(z * start),), 0.0, 0.0)
            assert math.isclose(high[0] - low[0], float(start * delta), rel_tol=0.0, abs_tol=1e-14)
            assert Fraction(-z**3 * (1 + z), 48) == delta
    assert r"\delta_{n+1}=(R_3(z)-R_2(z))\,y_n" in example
    assert r"y_n=1" in example and r"R_2(z) - R_3(z) = \frac{z^3(1+z)}{48} = -\delta_{n+1}" in example
    assert r"\delta_{n+1}=1/768" in after.split(r"\end{enumerate}", 1)[0]
    assert r"y_n=1" in caption and r"\abs{R_2(z)-R_3(z)}" in caption


def test_rk_stage_containment_and_field_regularity_not_trajectory_only():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.explicit import rk4

    # Smooth exact solution y=t^2, nonsmooth but Lipschitz field near that solution.
    for h in (0.25, 0.125, 0.0625):
        problem = InitialValueProblem(lambda t, y: (2 * t + abs(y[0] - t**2),), 0.0, (0.0,), h)
        error = rk4(problem, h).final_state[0] - h**2
        assert math.isclose(error, h**3 / 6 + h**4 / 12 + h**5 / 48, rel_tol=1e-12)
    ch5, = (CANONICAL / "band1").glob("ch05_*.tex")
    ch6, = (CANONICAL / "band1").glob("ch06_*.tex")
    assert r"\statevec{f}\in C^p" in ch5.read_text(encoding="ascii")
    proof = ch6.read_text(encoding="ascii")
    assert r"\hstep\max_i\abs{c_i}\le\delta" in proof and "Butcher-Schranke" in proof
    assert r"CT\exp(L_\Phi T)\hstep^p\le\rho/2" in proof


def test_bdf7_instability_certificate_uses_the_printed_rational_point():
    path, = (CANONICAL / "band1").glob("ch07_*.tex")
    text = path.read_text(encoding="ascii")
    match = re.search(r"w=(0\{,\}\d+)\+(1\{,\}\d+)\\,\\mathrm\{i\}", text)
    assert match and r"\rho^\prime(1)=\sigma(1)" in text
    x, y = (Fraction(value.replace("{,}", ".")) for value in match.groups())
    tail = [Fraction((-1) ** j * math.comb(7, j), j) for j in range(1, 8)]
    real, imag = Fraction(-420 * sum(tail)), Fraction(0)
    assert real == 1089 and x * x + y * y > Fraction(102, 100) ** 2
    for coefficient in tail:
        real, imag = real * x - imag * y + 420 * coefficient, real * y + imag * x
    assert real**2 + imag**2 < Fraction(1, 10**22)
    assert 1089 * Fraction(2, 100) ** 7 > Fraction(1, 10**9)


def test_centered_heat_remainder_and_all_node_maximum_bound():
    path, = (CANONICAL / "band1").glob("ch10_*.tex")
    text = path.read_text(encoding="ascii")
    assert text.count(r"\frac{\dx^5}{120}") >= 2 and text.count(r"\bigO(\dx^6)") >= 2
    assert r"E_{n+1}\le E_n+\hstep(C_t\hstep+C_x\dx^2)" in text
    for ratio in (Fraction(0), Fraction(2, 5), Fraction(1, 2), Fraction(3, 5)):
        weights = (ratio, 1 - 2 * ratio, ratio)
        assert sum(weights) == 1 and (sum(map(abs, weights)) == 1) == (ratio <= Fraction(1, 2))


def test_decay_event_count_keeps_the_terminal_fraction_and_clamp_sign():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers.advanced_qss import cheqss2, eliqss2
    from labs._mini_experiments.me08_quantization_accuracy.run import iter_qss_decay_segments

    for horizon in (0.125, 0.25, 0.5):
        segments = list(iter_qss_decay_segments(1, 0.25, horizon))
        mass = sum(s.duration * abs(s.x_coeffs[0]) / 0.25 for s in segments)
        assert segments[-1].terminal_evaluation and not segments[-1].is_event
        assert len(segments) - 1 < mass <= len(segments)
    for method in (eliqss2, cheqss2):
        ivp = InitialValueProblem(lambda t, y: (y[0],), 0.0, (0.0625,), 4.0, autonomous=True)
        result = method(ivp, 0.25, derivative_step=0.125, jacobian=lambda t, y: ((1.0,),))
        assert result.stats.accepted_steps == 0
        assert abs(result.final_state[0] - 0.0625 * math.exp(4.0)) > 0.25
    ch17, = (CANONICAL / "band2").glob("ch17_*.tex")
    ch18, = (CANONICAL / "band2").glob("ch18_*.tex")
    assert r"\frac{\Delta t_k}{\tau_k}" in ch17.read_text(encoding="ascii")
    stiff = ch18.read_text(encoding="ascii")
    assert r"0<X<\dq_i" in stiff and r"d=a_{11}d_0<0" in stiff and r"\sigma=\mathrm{sgn}(d)" in stiff


def test_offset_free_feedback_sign_and_conditional_stability():
    path, = (CANONICAL / "band3").glob("ch33_*.tex")
    text = path.read_text(encoding="ascii")
    theorem = text.split(r"\label{satz:III_11_offset_free}")[1].split(r"\end{satzbox}")[0]
    assert r"K_k\to K" in theorem and r"\|u_k-D_0\transpose U_k^*\|\to0" in theorem
    assert r"K_p&=D_0\transpose H^{-1}D\transpose\bar R_{\Delta u}D_0" in theorem
    assert r"A-BK_x&BK_p\\-K_x&K_p" in theorem
    assert r"\eta=-K_x\xi+K_p\eta" in text
    assert r"Endkosten-Stabilit" not in text
    # A=2, B=Q=R=1. The scalar Riccati weight stabilizes the nominal design.
    p = 2 + math.sqrt(5)
    assert math.isclose(p, 1 + 4 * p / (1 + p))
    for rate in (0, 10):
        hessian = p + 1 + rate
        kx, kp = 2 * p / hessian, rate / hessian
        for xi, eta in ((0, 1), (1, -2), (-2, 1)):
            u = -kx * xi + kp * eta
            assert abs(p * (2 * xi + u) + u + rate * (u - eta)) < 1e-13
        determinant = (2 - kx) * kp + kp * kx
        if rate:
            assert determinant > 1
        else:
            assert abs(2 - kx) < 1 and kp == 0


def test_exercise_distinguishes_manual_reevaluation_from_actual_rk23_retry():
    from unittest import TestCase

    from argesim_benchmarks.ivp import InitialValueProblem, IntegrationError
    from argesim_benchmarks.solvers import rk23

    calls = []

    def counted(t, y):
        calls.append(t)
        return y[1], -y[0] - 0.05 * len(calls) * y[1]

    problem = InitialValueProblem(counted, 0.0, (1.0, 0.0), 0.5)
    with TestCase().assertRaisesRegex(IntegrationError, "exceeded max_steps"):
        rk23(problem, initial_step=0.5, max_steps=2, rtol=1e-10, atol=1e-10)
    assert calls[:4] == [0.0, 0.25, 0.375, 0.5]
    assert len(calls) == 7 and 0 < calls[4] < calls[1]
    answer = _solution_part("appE_band2_p1_loesungen.tex", "II_1_2")
    assert r"c = 6" in answer and r"f\"unfte Aufruf" in answer and "neuen zweiten Stufe" in answer


def test_replaying_accepted_endpoints_does_not_change_internal_rk45_counts():
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.solvers import rk45

    calls = []

    def decay(t, y):
        calls.append(t)
        return (-y[0],)

    problem = InitialValueProblem(decay, 0.0, (1.0,), 1.0)
    sol = rk45(problem, rtol=1e-9, atol=1e-11, initial_step=0.5)
    before = len(calls)
    assert before == sol.stats.rhs_evaluations
    for t, y in zip(sol.times[1:], sol.states[1:]):
        assert problem.evaluate(t, y) == (-y[0],)
    assert len(calls) > before == sol.stats.rhs_evaluations
    answer = _solution_part("appE_band2_p1_loesungen.tex", "II_1_4")
    assert r"rhs\_evaluations} bleibt unver\"andert" in answer


def test_decay_interpolation_distinguishes_defect_envelope_from_cancellation():
    h = 0.2
    end = math.exp(-h)
    a = (2 * (1 - end) - h * (1 + end)) / h**3
    b = (3 * (end - 1) + h * (2 + end)) / h**2
    c, d = 3 * a + b, 2 * b - 1

    def defect(t):
        return t * (d + t * (c + a * t))

    critical = sorted((-c + s * math.sqrt(c**2 - 3 * a * d)) / (3 * a) for s in (-1, 1))
    first, second = critical
    assert [round(t, 6) for t in critical] == [0.042928, 0.158405]
    assert d < 0 and defect(first) < defect(0.1) < 0 < defect(second)
    assert abs(defect(h)) < 1e-12
    bound = max(abs(defect(t)) for t in critical) * math.expm1(0.1)
    assert round(bound * 1e6, 3) == 6.324
    answer = _solution_part("appE_band2_p1_loesungen.tex", "II_2_4")
    assert r"\frac{1 + E}{2}" in answer and r"0{,}158405" in answer
    assert r"\mathrm{e}^{-(\tau-s)}" in answer and r"0{,}1020" in answer


def test_step_ratio_and_banded_operation_count_are_conditional():
    path, = (CANONICAL / "band2").glob("ch13_*.tex")
    prompt = path.read_text(encoding="ascii").split(r"\label{ex:II_3_2}")[1].split(r"\end{aufgabe}")[0]
    assert r"\hstep_{\mathrm{alt}}=\hstep = 0{,}05" in prompt
    assert [Fraction(r * r, 1 + 2 * r) for r in (1, 2)] == [Fraction(1, 3), Fraction(4, 5)]
    answer = _solution_part("appE_band2_p1_loesungen.tex", "II_3_3")
    assert 2145**3 / (2145 * 33**2) == 4225
    assert "halbe Bandbreite" in answer and "begrenzt den Laufzeitgewinn nicht" in answer


def test_pendulum_step_limit_is_not_a_reachable_maximum():
    from unittest import TestCase

    from argesim_benchmarks.ivp import IntegrationError
    from argesim_benchmarks.solvers.dae import rattle_circle_step

    for length in (0.25, 1.0, 4.0):
        for h in (0.25, 1.0, 2.0):
            g = 2 * length / h**2
            with TestCase().assertRaisesRegex(IntegrationError, "branch"):
                rattle_circle_step((length, 0.0), (0.0, 0.0), h, length=length, acceleration=(0.0, -g))
    answer = _solution_part("appE_band2_p1_loesungen.tex", "II_4_4")
    assert r"0 < \mathrm{e}^{-s/\epsilon} \le \mathrm{e}^{-s}" in answer and "Supremum" in answer


def test_single_bounce_budget_is_an_exercise_assumption():
    lab = (ROOT / "labs/core_bachelor/experiments/beispiele/ball.py").read_text(encoding="ascii")
    assert "time_budget = 1e-9" in lab and "2*k*G*time_budget" in lab
    assert math.isclose(2e-14 / (4 * math.ulp(0.5)), 45.03599627370496)
    path, = (CANONICAL / "band2").glob("ch15_*.tex")
    prompt = path.read_text(encoding="ascii").split(r"\label{ex:II_5_4}")[1].split(r"\end{aufgabe}")[0]
    assert "Rundungsreserve" in prompt and "XTOL" in prompt and r"10^{-9}" in prompt


def test_tangent_root_splitting_and_coupled_quantization_band():
    from argesim_benchmarks.solvers.advanced_qss import _bounded_coupled_update

    def shifted(s):
        return 1000 * (s - Fraction(1, 5))**2 * (s - Fraction(7, 10)) - Fraction(1, 10**14)

    endpoint = Fraction(7, 10)
    assert shifted(endpoint) < 0 < shifted(endpoint + Fraction(1, 250 * 10**14))
    roots = _solution_part("appE_band2_loesungen.tex", "II_7_4")
    assert r"\delta/250+\bigO(\delta^2)" in roots
    pair = _bounded_coupled_update(
        (1.0, 0.0), ((-50.5, 49.5), (49.5, -50.5)), ((0.0,), (0.0,)), (0.05, 0.05), 1, 1.0
    )
    assert pair is not None and [round(p[0], 5) for p in pair] == [0.95, 0.0489]
    band = _solution_part("appE_band2_loesungen.tex", "II_8_3")
    assert "0{,}04890" in band and "Bisektion" in band


def test_safe_lookahead_and_ipc_crossover_respect_equality():
    for slope, h in ((0, Fraction(1, 5)), (Fraction(3, 10), Fraction(1, 10))):
        assert slope * h + h**2 == Fraction(1, 25)
    costs = [50000 + 12 * (25000 // k) for k in (1, 2, 3)]
    assert costs[0] > costs[1] == 200000 > costs[2]
    window = _solution_part("appE_band2_loesungen.tex", "II_10_3")
    assert r"\emph{vor} diesem Termin" in window
    time = _solution_part("appE_band2_loesungen.tex", "II_10_4")
    assert all(t in time for t in ("Gleichstand", "383{,}7", "501{,}3", "2284", "Parallelit"))


def test_bgk_margin_and_roundoff_are_distinct_from_exact_conservation():
    tau = [0.5 + 3 * u * 256 / 3200 for u in (0.05, 0.005)]
    assert tau == [0.512, 0.5012]
    margin = _solution_part("appE_band2_loesungen.tex", "II_11_2")
    mass = _solution_part("appE_band2_loesungen.tex", "II_11_4")
    assert "garantiert keinen stabilen Lauf" in margin
    assert "Massenskala" in mass and "Summationsreihenfolge" in mass and r"\sim 10^{-14}" not in mass


def test_fixed_and_adaptive_observation_budgets_are_not_the_same_average():
    answer = _solution_part("appE_band3_p1_loesungen.tex", "III_1_5")
    scenarios = [((0, 0, 0), 10), ((0, 1, 0), 14), ((1, 0, 0), 34), ((1, 0, 1), 35)]
    possible = []
    for mask in range(8):
        groups = {}
        for sensors, value in scenarios:
            row = tuple(s for j, s in enumerate(sensors) if mask & (1 << j))
            groups.setdefault(row, []).append(value)
        if all(max(v) - min(v) <= 3 for v in groups.values()):
            possible.append(mask)
    assert possible == [3, 7]
    assert sum(2 - row[0] for row, _ in scenarios) / 4 == 1.5
    assert "gleich wahrscheinlichen" in answer and "Vor jeder Messung" in answer


def test_pin_impact_and_analytic_examples_round_only_the_final_values():
    energy = 9.81 * (math.cos(math.pi / 12) - math.cos(math.pi / 3))
    assert round(-math.sqrt(2 * energy), 6) == -3.023486
    assert round(-math.sqrt(2 * round(energy, 6)), 6) == -3.023485
    cosine = math.cos(math.pi / 12) - energy / (9.81 * 0.4)
    assert round(-math.degrees(math.acos(cosine * 2 / 3)), 2) == -97.62
    file = "appE_band3_p1_loesungen.tex"
    rod = _solution_part(file, "III_2_2")
    assert "-3{,}023486" in rod and "-97{,}62" in rod
    assert r"\ln(0{,}95) \approx 4{,}1035" in _solution_part(file, "III_2_3")
    flight = _solution_part(file, "III_2_4")
    assert round(9 * math.sqrt(10 / 9.81), 6) == 9.086738
    assert r"= 2{,}6\,t_1 \approx 2{,}625058" in flight and r"= 9\,t_1 \approx 9{,}086738" in flight


def test_common_quantized_lif_state_preserves_the_internal_cancellation():
    from argesim_benchmarks.models.c01_lithium_cluster import C01Parameters, c01_rhs

    loss = 1e4
    rhs = c01_rhs(C01Parameters(loss_f=loss, production=2.0))
    for f in (9.965, 9.975, 9.985):
        for r, m in ((84.99, 1.674), (84.5, 1.6)):
            dr, dm, df = rhs(0.0, (r, m, f))
            defect = 3 * dr + 2 * dm + df - (2 - loss * 9.975)
            assert math.isclose(defect, loss * (9.975 - f), abs_tol=1e-9)
    answer = _solution_part("appE_band3_p1_loesungen.tex", "III_2_5")
    assert r"P-L_{\text{loss}}q_f" in answer and r"L_{\text{loss}}(f-q_f)" in answer


def test_c21_two_iterates_are_not_two_exact_roots():
    def residual(z):
        return 0.2 - z + 2e-7 * math.expm1(z / 0.026)

    def derivative(z):
        return -1 + 2e-7 * math.exp(z / 0.026) / 0.026

    for start, signed in ((0.2, 1.017448), (0.36, -0.206215)):
        z = start
        for k in range(8):
            z -= residual(z) / derivative(z)
            assert derivative(z) * derivative(start) > 0
            if k == 1 and start == 0.36:
                assert round(z, 6) == 0.352117
                assert math.isclose(residual(z), 1.713541087e-4, rel_tol=1e-8)
        assert abs(residual(z)) < 1e-13
        assert round(-1 / derivative(z), 6) == signed
    answer = _solution_part("appE_band3_p1_loesungen.tex", "III_2_5")
    assert all(v in answer for v in ("1{,}017448", "-0{,}206215", "1{,}71354", "F_{zz}=1/U_T"))
    chapter, = (CANONICAL / "band3").glob("ch24_*.tex")
    assert "auf seiner Seite" in chapter.read_text(encoding="ascii")


def test_replication_and_injection_require_explicit_assumptions():
    assert math.ceil(128 * math.log(200)) == 679
    assert math.ceil((2.576 * 25 / 10)**2) == 42
    experiment = _solution_part("appE_band3_p1_loesungen.tex", "III_3_4")
    assert "Korrelation" in experiment and "Normalapproximation garantiert" in experiment
    for side in (1, 2):
        pore_volume = 0.25 * 4 * side**2
        source = 172800 / pore_volume
        assert source * pore_volume * 10 == 1728000
    injected = _solution_part("appE_band3_p1_loesungen.tex", "III_4_3")
    assert "gleicher Anfangsmasse" in injected and "Abfluss oder Abbau" in injected


def test_cp2_archived_rom_uses_three_outputs_for_qss4_and_seven_only_for_finishers():
    data = ROOT / "labs/kavitaet_vollgitter/results/daten"
    rows = [json.loads(p.read_bytes()) for p in (data / "rom_qss").glob("*.json")]
    assert len(rows) == 19 and all(r["rank"] == 24 and r["cpu_limit"] == 180 for r in rows)
    assert sum(r["status"] == "TimeoutError" for r in rows) == 9
    assert sum(r["status"] == "IntegrationError" for r in rows) == 1
    completed = [r for r in rows if r["status"] == "Ziel erreicht"]
    assert len(completed) == 9 and all(len(r["observations"]) == 7 for r in completed)
    peaks = [100 * max(d["ns_rel"] for d in r["observations"]) for r in completed]
    assert (round(min(peaks), 2), round(max(peaks), 2)) == (18.06, 84.41)
    qss4, = (r for r in rows if r["method"] == "qss4")
    assert qss4["status"] == "TimeoutError" and len(qss4["observations"]) == 3
    obs = qss4["observations"][-1]
    assert (obs["step"], obs["t_star"]) == (16384, 6.4)
    assert round(obs["ns_rel"] * 100, 2) == 18.26 and round(obs["zeit_rel"] * 100, 5) == 0.00243
    with (data / "galerkin_referenz.csv").open(newline="", encoding="ascii") as f:
        same, = (r for r in csv.DictReader(f) if int(r["step"]) == obs["step"])
    assert round(float(same["relative_ns"]) * 100, 2) == 18.26
    path, = (CANONICAL / "band3").glob("ch27_*.tex")
    chapter = path.read_text(encoding="ascii")
    assert all(v in chapter for v in ("18{,}06", "84{,}41", "0{,}00243", "AB2", "Radau"))
    assert r"x=S^{-1}V\transpose\vorticity" in chapter and "ohne Mittelwertabzug" in chapter
    answer = _solution_part("appE_band3_p1_loesungen.tex", "III_5_4")
    assert r"VV\transpose\vorticity" in answer and "reduzierten Modells zur AB2" in answer


def test_cp2_component_prefixes_do_not_share_a_common_final_time():
    csv_path = ROOT / "labs/kavitaet_vollgitter/results/daten/voll_komponenten.csv"
    with csv_path.open(encoding="ascii", newline="") as stream:
        runs = {r["method"]: r for r in csv.DictReader(stream)}
    assert len(runs) == 19 and all(float(v["cpu_limit"]) == 240 for v in runs.values())
    assert runs["qss3"]["last_time"] != runs["qss4"]["last_time"]
    path, = (CANONICAL / "band3").glob("ch27_*.tex")
    chapter = path.read_text(encoding="ascii")
    for method in ("qss3", "qss4"):
        assert runs[method]["status"] == "TimeoutError"
        value = format(100 * float(runs[method]["partial_ns_rel"]), ".5f").replace(".", "{,}")
        assert chapter.count(value) >= 2
    assert "Kernzeit" in chapter and r"180\,\text{s}$ CPU" in chapter
    assert r"voll\_komponenten.csv" in chapter and r"galerkin\_referenz.csv" in chapter


def test_time_split_and_transfer_to_an_independent_ride_are_separate_questions():
    from unittest import TestCase

    from argesim_benchmarks.solvers.sciml.diagnostics import ChronologicalGroupSplit

    split = ChronologicalGroupSplit(train_frac=0.6, val_frac=0.2, embargo=64)
    windows = split.split(10000)
    assert [(int(w[0]), int(w[-1])) for w in windows] == [(0, 5999), (6064, 8063), (8128, 9999)]
    with TestCase().assertRaisesRegex(ValueError, "data leakage"):
        split.split(10000, groups=["one"] * 10000)
    plan = _solution_part("appE_band3_loesungen.tex", "III_7_4")
    assert "8128" in plan and "getrennte Fahrten" in plan


def test_operator_exercise_separates_boundary_and_sample_geometry():
    points = ((0.0, 0.0), (0.5, 0.5), (1.0, 1.0))
    assert min(math.dist(points[1], p) for p in points) == 0.0
    assert min(min(x, 1 - x) for x in points[1]) == 0.5
    answer = _solution_part("appE_band3_loesungen.tex", "III_8_4")
    assert "SFNO" in answer and "Windbasis" in answer
    assert "GINO" in answer and "FNOGNO" not in answer and "allen Eingabepunkten" in answer
    assert "Sinusentwicklung" in answer


def test_projecting_the_mass_balance_does_not_guarantee_nonnegativity():
    raw = (-0.5, 1.0)
    projected = [c + (1 - sum(raw)) / 2 for c in raw]
    assert sum(projected) == 1 and min(projected) < 0
    assert sum(max(c, 0) for c in projected) > 1
    answer = _solution_part("appE_band3_loesungen.tex", "III_9_4")
    assert "Phasen" in answer and "Abschneiden" in answer and "letzten g" in answer
    assert "sofort erkennt" not in answer and "Fehlalarme" in answer


def test_control_and_method_decisions_state_their_validity_checks():
    control = _solution_part("appE_band3_loesungen.tex", "III_11_4")
    assert "beispielsweise zwei Thermistoren" in control and "PBH-Rang" in control
    methods = _solution_part("appE_band3_loesungen.tex", "III_12_2")
    assert "Gleiche Randvorzeichen" in methods and "Optimierungsstatus" in methods
    assert "Dirichlet" in methods and "DST-I" in methods
    chapter, = (CANONICAL / "band3").glob("ch34_*.tex")
    text = chapter.read_text(encoding="ascii")
    assert "vorgegebener Fehlertoleranz" in text
    assert r"jede m\"ogliche Sch\"onung" not in text


def test_surrogate_audit_separates_input_ambiguity_from_a_solver_fallback():
    cost = Fraction(48900, 1226)
    assert math.ceil(cost) == 40
    audit = _solution_part("appE_band3_loesungen.tex", "III_12_3")
    assert "Dissipation" in audit and "GPU" in audit and "Referenz" in audit
    fallback = _solution_part("appE_band3_loesungen.tex", "III_12_4")
    assert "fehlende Information" in fallback and "Einzelfall" in fallback
    assert "Mess- und Rechenfehler" in fallback and "verifizierten Bereichs" in fallback


def test_rattle_does_not_admit_a_subnormal_radial_component_at_startup():
    from unittest import TestCase

    from argesim_benchmarks.solvers.dae import rattle_circle_step

    q = (math.sqrt(15.0) / 4, -0.25)
    u = math.ulp(0.0)
    for vx in (u, -u, 2 * u, -2 * u):
        with TestCase().assertRaisesRegex(ValueError, "tangent"):
            rattle_circle_step(q, (0.0, vx), 0.01, acceleration=(0.0, 0.0))


def test_rattle_relative_band_has_no_absolute_floor():
    from unittest import TestCase

    from argesim_benchmarks.solvers.dae import rattle_circle_step

    u = math.ulp(0.0)
    vy = math.ldexp(u, 44)
    for vx in (u, -u):
        # The two neighboring tangential components straddle the exact tolerance.
        for value in (vy, math.nextafter(vy, 0.0)):
            v = (vx, value)
            inside = (2**44 * Fraction(vx)) ** 2 <= sum(Fraction(x) ** 2 for x in v)
            if inside:
                rattle_circle_step((1.0, 0.0), v, 1.0, acceleration=(0.0, 0.0))
            else:
                with TestCase().assertRaisesRegex(ValueError, "tangent"):
                    rattle_circle_step((1.0, 0.0), v, 1.0, acceleration=(0.0, 0.0))


def test_rattle_radial_and_tangential_subnormal_kicks_are_distinct():
    from argesim_benchmarks.ivp import IntegrationError
    from argesim_benchmarks.solvers.dae import rattle_circle_step

    q = (0.5,) * 4
    rest = (0.0,) * 4
    u = math.ulp(0.0)
    for kick in (u, -u):
        tangent = (kick, -kick) * 2
        assert rattle_circle_step(q, rest, 1.0, acceleration=(2 * kick, -2 * kick) * 2) == (q, tangent)
        try:
            result = rattle_circle_step(q, rest, 1.0, acceleration=(2 * kick,) * 4)
        except IntegrationError as exc:
            assert "tangency" in str(exc)
        else:
            assert result == (q, rest)


def test_rattle_rechecks_the_rounded_pivot_with_the_strict_bound():
    from unittest import TestCase

    from argesim_benchmarks.ivp import IntegrationError
    from argesim_benchmarks.solvers.dae import _finish_circle_velocity

    u = math.ulp(0.0)
    q = (0.6, 0.8)
    for k in (u, -u):
        v = (4 * k, -3 * k)
        assert _finish_circle_velocity(q, v, (1.0, 0.0), 1.0) == v
        # The pivot would require -3*k/4, which rounds back to -k.
        with TestCase().assertRaisesRegex(IntegrationError, "tangency"):
            _finish_circle_velocity(q, (k, -k), (1.0, 0.0), 1.0)


def test_rattle_pendulum_does_not_report_spurious_zero_residual():
    from unittest import TestCase

    from argesim_benchmarks.ivp import IntegrationError
    from argesim_benchmarks.solvers.dae import solve_rattle_pendulum

    with TestCase().assertRaisesRegex(IntegrationError, "tangency"):
        solve_rattle_pendulum(
            initial_position=(math.sqrt(15.0) / 4, -0.25), t_bound=1.0, step=1.0,
            gravity=2 * math.ulp(0.0),
        )


def test_rattle_pendulum_checks_tangency_after_damping():
    from unittest import TestCase

    from argesim_benchmarks.ivp import IntegrationError
    from argesim_benchmarks.solvers.dae import solve_rattle_pendulum

    with TestCase().assertRaisesRegex(IntegrationError, "tangency"):
        solve_rattle_pendulum(
            initial_position=(math.sqrt(15.0) / 4, -0.25), t_bound=1.0, step=1.0,
            gravity=1.0, damping=1482.0,
        )


def test_rattle_blind_spec_carries_exact_entry_and_trial_scales(tmp_path):
    from tools.review_workflows.w04_algorithm_reconstruction import extract_blind_algorithm_bundle

    path, = (CANONICAL / "band1").glob("ch08_*.tex")
    extract_blind_algorithm_bundle(path, output_dir=tmp_path, root=ROOT)
    spec = (tmp_path / path.stem / "algorithm_spec.md").read_text(encoding="ascii")
    assert r"(2^{44}A\transpose B)^2\le(A\transpose A)(B\transpose B)" in spec
    assert r"\max(B\transpose B,C\transpose C)" in spec
    assert "gerundete Ergebnis" in spec and "Schritt~1" in spec


def test_cheqss2_signed_contacts_follow_curvature_in_both_directions():
    from argesim_benchmarks.solvers.advanced_qss import _generalised_liqss_candidate

    a, dq = -2.0, 0.125
    for u0 in (2.0, -2.0):
        sigma = math.copysign(1.0, a * u0)
        (q0, q1), horizon = _generalised_liqss_candidate(
            0, [[0.0]], [[0.0, 0.0]], [[u0, 0.0]], [[a]], dq, 2, "chebyshev"
        )
        times = (0.0, horizon / 2, horizon)
        errors = [(a * q0 + u0) * t + a * q1 * t**2 / 2 - q0 - q1 * t for t in times]
        assert math.dist([p / dq for p in errors], (sigma, -sigma, sigma)) < 1e-10
        assert abs(a * q0 + u0 + a * q1 * horizon / 2 - q1) < 1e-10
    path, = (CANONICAL / "band2").glob("ch18_*.tex")
    text = path.read_text(encoding="ascii")
    assert r"$p_i/\dq_i$" in text and r"$\sigma,-\sigma,\sigma$" in text
    assert r"d=a_{11}d_0<0" in text


def test_cheqss2_plot_and_worked_polynomial_select_the_positive_start():
    path, = (CANONICAL / "band2").glob("ch18_*.tex")
    lines = path.read_text(encoding="ascii").splitlines()
    caption, = (s for s in lines if s.endswith("{fig:II_08b_bands_v11}"))
    example, = (s for s in lines if r"p(t) = 0{,}01 - 0{,}16" in s)
    horizon = Fraction(1, 2)
    for t, value in zip((0, horizon / 2, horizon), (1, -1, 1)):
        assert 1 - 16 * t + 32 * t**2 == value
    assert r"In A--C gilt $\sigma=+1$" in caption and r"$\sigma=+1$" in example


def test_multistep_error_bound_keeps_the_lipschitz_rate_separate():
    path, = (CANONICAL / "band1").glob("ch07_*.tex")
    text = path.read_text(encoding="ascii")
    # BDF2 has alpha_0=3/2, sum|beta_j|=1. Time-unit changes leave h*K_L invariant.
    for scale in (Fraction(1, 1000), Fraction(1), Fraction(1000)):
        step, rate = scale / 16, 3 / scale
        for lipschitz in (0, rate):
            growth = 2 * lipschitz / Fraction(3, 2)
            assert step * growth == (Fraction(1, 4) if lipschitz else 0)
            assert step * lipschitz / Fraction(3, 2) <= step * growth <= Fraction(1, 2)
    assert r"K_L=\frac{ML}{\abs{\alpha_0}}\sum_{j=0}^k\abs{\beta_j}" in text
    assert r"M(E_{k-1}+d_h)+K_L\hstep\sum_{\ell=k}^{m}E_\ell" in text
    assert r"2M(E_{k-1}+d_h)\exp(2K_L(\tend-\tzero))" in text


def test_lax_convergence_quantifies_over_the_whole_banach_space():
    path, = (CANONICAL / "band1").glob("ch10_*.tex")
    text = path.read_text(encoding="ascii")
    # For S(t)=I, C_n doubles only coordinate n. It is eventually exact on
    # every finitely supported vector, but fails on v_j=2**(-j) at t=1.
    for n in (4, 8, 16):
        v_n = Fraction(1, 2**n)
        assert 2**n * v_n - v_n == 1 - v_n >= Fraction(15, 16)
    assert "Banach--Steinhaus" in text and "stark stetige Halbgruppe" in text
    assert r"\norm{C_\nu^n v-S(n\hstep_\nu)v}" in text
    assert r"jedes $v\in X$" in text and r"\norm{C_\nu^n}<\infty" in text


def test_qss_vector_estimate_uses_scaled_matrix_and_defect_together():
    path, = (CANONICAL / "band2").glob("ch17_*.tex")
    text = path.read_text(encoding="ascii")
    # Change units in the second coordinate of the fixed scaled row (-1, 2).
    for unit in (Fraction(1, 1000), Fraction(1), Fraction(1000)):
        d1, d2 = Fraction(1, 8), unit / 4
        row = (-1, 2 * d1 / d2)
        assert abs(row[0]) + abs(row[1] * d2 / d1) == 3
        assert abs((row[0] * -d1 + row[1] * d2) / d1) == 3
    assert r"D^{-1}\mat{A}D" in text
    assert r"\norm{D^{-1}\statevec{\delta}}_\infty\le1" in text
    assert r"\norm{D^{-1}\statevec{e}}_\infty" in text


def test_decay_full_event_times_are_bounded_on_every_finite_prefix():
    from labs._mini_experiments.me08_quantization_accuracy.run import iter_qss_decay_segments

    path, = (CANONICAL / "band2").glob("ch17_*.tex")
    text = path.read_text(encoding="ascii")
    horizon, rate, quantum = 0.75, 1.5, 1 / 128
    for p in (1, 2, 3):
        q = math.factorial(p) * quantum
        lower = (q / (1 + quantum)) ** (1 / p) / rate
        upper = (2 * math.exp(rate * horizon) * q) ** (1 / p) / rate
        segments = list(iter_qss_decay_segments(p, quantum, horizon, rate=rate))
        assert 1 < len(segments) <= 1 + horizon / lower
        for segment in segments:
            full = (quantum / abs(segment.x_coeffs[-1])) ** (1 / p)
            assert lower <= full <= upper
            assert math.isclose(segment.duration, min(full, horizon - segment.t_start))
    assert r"\frac{p!\,\dq}{1+\dq}" in text and r"2\,\mathrm e^{aT}p!\,\dq" in text
    assert text.index(r"0<\frac{1}{a}") < text.index(r"\frac{\Delta t_k}{\tau_k}")


def test_group_qss_first_hit_requires_a_complete_taylor_restart():
    path, = (CANONICAL / "band2").glob("ch17_*.tex")
    text = path.read_text(encoding="ascii")
    for p in (3, 4):
        peak = max(map(abs, (0, -(2**p), 1)))
        hit = Fraction(1, 2)
        assert peak * hit**p == 1
        assert peak * hit**p + hit > 1  # With a positive linear defect the hit is earlier.
    assert r"x_i(t_k+s)-q_i(t_k+s)=x_{i,p}s^p" in text
    assert r"s_*=(\dq/\norm{\statevec{x}_p}_\infty)^{1/p}" in text
    assert r"\min(s_*,T-t_k)" in text and r"\statevec{x}_p=\zero" in text


def test_matched_pair_defect_decreases_even_at_an_interior_state_minimum():
    from argesim_benchmarks.solvers.advanced_qss import _coupled_backward_coefficients

    path, = (CANONICAL / "band2").glob("ch18_*.tex")
    text = path.read_text(encoding="ascii")
    matrix = ((-2.0, 1.0), (1.0, -2.0))
    inputs = ((-1.0, 3.0), (-1.0, 3.0))
    pair = _coupled_backward_coefficients((1.0, 1.0), matrix, inputs, 2, 1.0)
    for constant, slope in pair:
        assert abs(constant) < 1e-14 and abs(slope - 1) < 1e-14
    nodes = [Fraction(j, 8) for j in range(9)]
    states = [s + (1 - s) ** 2 for s in nodes]
    defects = [x - s for x, s in zip(states, nodes)]
    assert defects == sorted(defects, reverse=True)
    assert states[0] == states[-1] == 1 and min(states) == states[4] == Fraction(3, 4)
    assert r"x_\alpha(0)-q_\alpha(0)\bigr)(1-s/H)^p" in text
    assert r"u_\alpha(s)=3s-1" in text and r"x_\alpha(s)=s+(1-s)^2" in text


def test_each_solution_target_follows_its_own_heading_in_source_and_inventory():
    targets = {}
    for path in (CANONICAL / "appendices").glob("appE_*loesungen.tex"):
        lines = path.read_text(encoding="ascii").splitlines()
        for i, line in enumerate(lines):
            match = re.search(r"\\label\{sol:([^}]+)\}", line)
            if not match:
                continue
            key = match.group(1)
            assert key not in targets and i > 0
            assert lines[i - 1].startswith(r"\subsection*") and "{ex:" + key + "}" in lines[i - 1]
            assert line.startswith(r"\label{sol:")
            targets[key] = (path.relative_to(ROOT).as_posix(), i)
    assert len(targets) >= 142
    indexed = {}
    with (QUALITY / "v12/section-inventory.csv").open(encoding="ascii") as stream:
        for row in csv.DictReader(stream):
            for key in re.findall(r"sol:([A-Za-z0-9_]+)", row["anchors"]):
                assert key not in indexed and "{ex:" + key + "}" in row["heading"]
                indexed[key] = (row["path"], int(row["candidate_line"]))
    assert indexed == targets


def test_unnumbered_solution_and_example_titles_get_their_own_destination():
    text = (CANONICAL / "preamble.tex").read_text(encoding="ascii")
    for level in ("subsection", "subsubsection"):
        numbered = "\\titleformat{\\" + level + "}"
        unnumbered = "\\titleformat{name=\\" + level + ",numberless}"
        assert text.count(numbered) == text.count(unnumbered) == 1
        style = text.split(numbered, 1)[1].strip().splitlines()[0]
        variant = text.split(unnumbered, 1)[1].strip().splitlines()
        assert variant[0] == style
        assert variant[1].strip() == r"{}{0pt}{\phantomsection}"


def test_group_first_hit_panel_uses_the_shared_band_and_restarted_defect():
    folder = ROOT / "book/figures/band2"
    name = "fig_II_08_liqss_mliqss_equilibria_v11"
    producer = folder / "generate_band2_v11_figures.py"
    tree = ast.parse(producer.read_bytes())
    builder, = (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build_v11_08")
    label = r"$s_* = (\Delta Q/\|\mathbf{x}_p\|_\infty)^{1/p}$"
    assert any(
        isinstance(node, ast.Constant) and node.value == "Gruppen-QSS\n" + label
        for node in ast.walk(builder)
    )
    svg = folder / f"{name}.svg"
    assert f"<!-- {label} -->" in svg.read_text(encoding="utf-8")
    manifest = ROOT / "docs/quality/grand_revision/traceability/manifests/m11_fig_v11.json"
    row, = (r for r in json.loads(manifest.read_bytes())["records"] if r.get("figure_id") == name)
    for path, key in ((svg, "svg_sha256"), (svg.with_suffix(".pdf"), "data_sha256")):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row[key]
    path, = (CANONICAL / "band2").glob("ch18_*.tex")
    caption, = (line for line in path.read_text(encoding="ascii").splitlines() if name + ".pdf" in line)
    for phrase in (
        r"\statevec{u}_0=\zero", "relatives Quantum mit Untergrenze",
        r"vollst\"andigem Neustart", r"x_i-q_i=x_{i,p}s^p",
        r"In einheitlichen Koordinaten mit gemeinsamem $\dq>0$",
        r"\statevec{x}_p\ne\zero", r"\min(s_*,T-t_k)", r"\statevec{x}_p=\zero",
    ):
        assert phrase in caption
    # Residual linear terms and individual component bands change the hit.
    for s in (Fraction(1, 4), Fraction(1, 2)):
        assert (s + 8 * s**3 < 1) == (s < Fraction(1, 2))
    hits = [max(Fraction(1, 20), abs(x) / Fraction(10)) / a for x, a in [(2, 2), (0, 1)]]
    assert hits == [Fraction(1, 10), Fraction(1, 20)]


def test_qss_summary_distinguishes_intrinsic_segments_from_a_ramp_without_hits():
    from argesim_benchmarks.solvers.qss import InitialValueProblem, qss2

    for horizon in (0.5, 2.0):
        ramp = InitialValueProblem(lambda t, y: (1.0,), 0.0, (0.0,), horizon, autonomous=True)
        for exponent in (4, 8, 16, 24, 32):
            result = qss2(ramp, 2.0**-exponent, max_events=8)
            assert result.stats.accepted_steps == 0
            assert result.times == (0.0, horizon) and result.states[-1] == (horizon,)
    path, = (CANONICAL / "band2").glob("ch17_*.tex")
    text = path.read_text(encoding="ascii")
    box = text.split("[Merksatz zu QSS1--QSS4]", 1)[1].split(r"\end{merksatz}", 1)[0]
    assert "alle niedrigeren Potenzen" in box and r"x_i-q_i=c_p s^p" in box
    assert r"$s_*=(\dq_i/|c_p|)^{1/p}$" in box
    assert r"0<c\le |c_p|\le C" in box and r"unabh\"angig vom Quantum" in box
    assert "$c_p=0$" in box and "keinen eigenen Treffer" in box
    assert "fremdes Ereignis" in box and "Zeitende" in box


def test_qss1_local_step_ratio_does_not_determine_finite_event_counts():
    from labs._mini_experiments.me08_quantization_accuracy.run import iter_qss_decay_segments

    for horizon, counts in ((0.1, (0, 761)), (1.0, (5, 5057))):
        for m, n in zip((8, 8000), counts, strict=True):
            actual = sum(s.is_event for s in iter_qss_decay_segments(1, 1 / m, horizon, rate=1.0))
            assert actual == n
            # At the kth restart q = 1-k/m, hence the next duration is 1/(m-k).
            t = math.fsum(1 / (m - k) for k in range(n))
            assert t < horizon < t + 1 / (m - n)
    path, = (CANONICAL / "band2").glob("ch17_*.tex")
    text = path.read_text(encoding="ascii")
    assert r"1000$-mal so viele Meldungen" not in text
    opening = text.split(r"\label{sec:II_7_hoehere_ordnung}", 1)[1].split(r"\begin{equation}", 1)[0]
    assert r"einen Neustart mit $x_i(t_k)=\qstate{i}(t_k)$" in opening
    assert r"fester Steigung $v_i\ne0$" in opening and r"s_*=\dq_i/|v_i|" in opening
    assert "nicht zwingend um genau diesen Faktor" in opening


def test_grid_introduction_points_to_the_first_mol_section_in_volume_one():
    pde, = (CANONICAL / "band1").glob("ch10_*.tex")
    text = pde.read_text(encoding="ascii")
    before, after = text.split(r"\label{sec:I_10_mol}")
    assert before.count(r"\section{") == 1 and r"\label{ch:I_10}" in before
    assert r"\label{eq:I_10_heat}" in after.split(r"\section{", 1)[0]
    intro, = (CANONICAL / "band2").glob("ch21_*.tex")
    line, = (s for s in intro.read_text(encoding="ascii").splitlines() if "{sec:I_10_mol}" in s)
    assert r"\volref[Abschn.~10.1]{I}{sec:I_10_mol}" in line


def test_c21_catalog_points_to_the_diode_equation_in_volume_one():
    dae, = (CANONICAL / "band1").glob("ch08_*.tex")
    before, _ = dae.read_text(encoding="ascii").split(r"\label{eq:I_8_c21_diode_dae}")
    assert r"\label{ch:I_8}" in before
    assert before.count(r"\begin{equation}") == 4 and before.count(r"\end{equation}") == 3
    assert "F(b, z) = b - z" in before.rsplit(r"\begin{equation}", 1)[1]
    catalog, = (CANONICAL / "appendices").glob("appB_*.tex")
    entry = catalog.read_text(encoding="ascii").split(r"\label{sec:appB_A13}", 1)[1].split(r"\section", 1)[0]
    assert r"\volref[Gl.~(8.4)]{I}{eq:I_8_c21_diode_dae}" in entry


def test_bs32_rejection_uses_the_unrounded_pair_difference():
    chapter, = (CANONICAL / "band1").glob("ch06_*.tex")
    text = chapter.read_text(encoding="ascii")
    trial = text.split(r"\label{bsp:I_6_bs32_hand}")[1].split("Schrittversuch 2")[0]
    h = Fraction(2, 5)
    k1 = -2
    k2 = -2 * (1 + h * k1 / 2)
    k3 = -2 * (1 + 3 * h * k2 / 4)
    third = 1 + h * (2 * k1 + 3 * k2 + 4 * k3) / 9
    k4 = -2 * third
    second = 1 + h * (7 * k1 + 6 * k2 + 8 * k3 + 3 * k4) / 24
    delta = third - second
    error = abs(delta) / Fraction(1, 500)
    assert (third, second) == (Fraction(163, 375), Fraction(811, 1875))
    assert (delta, error) == (Fraction(4, 1875), Fraction(16, 15))
    assert r"= 163/375 \approx 0{,}43466667" in trial
    assert r"k_4 &= -2\,y^{[3]} = -326/375 \approx -0{,}86933333" in trial
    assert r"- \frac{1}{8}\cdot\frac{326}{375}\right) = 811/1875 \approx 0{,}43253333" in trial
    assert r"y^{[3]} - y^{[2]} = 4/1875 \approx 0{,}00213333" in trial
    assert r"\frac{4/1875}{1/500} = \frac{16}{15} \approx 1{,}066667 > 1" in trial
    assert round(float(h) * 0.9 * float(error) ** (-1 / 3), 6) == 0.352338
    assert r"(16/15)^{-1/3}" in trial
    assert r"\approx 0{,}4\cdot 0{,}880845\,\unit{s} \approx 0{,}352338" in trial


def _tex_decimal(number, digits):
    return f"{float(number):.{digits}f}".replace(".", "{,}")


def test_brent_hand_trace_rounds_the_scaled_residual_only_for_display():
    from argesim_benchmarks.solvers.roots import brentq

    calls = []

    def residual(t):
        value = math.cos(t) - 0.35
        calls.append((t, value))
        return value

    brentq(residual, 0.2, 1.5)
    (a, fa), (b, fb) = calls[:2]
    assert (a, b) == (0.2, 1.5) and fa > -fb > 0
    assert round(fb / fa, 6) == round(round(fb, 6) / round(fa, 6), 6) == -0.443227
    chapter, = (CANONICAL / "band2").glob("ch15_*.tex")
    trace = chapter.read_text(encoding="ascii").split(r"\label{bsp:II_5_brent_ulp}")[1].split("Teil 2")[0]
    assert "Wir runden nur die Anzeige und rechnen mit voller Genauigkeit weiter." in trace
    assert r"g(0{,}2) \approx +" + _tex_decimal(fa, 6) in trace
    assert r"g(1{,}5) \approx " + _tex_decimal(fb, 6) in trace
    assert r"v = g(b)/g(a) \approx -0{,}443227" in trace
    assert r"\frac{-0{,}443227}{-0{,}443227 - 1{,}0}" in trace
    assert "-0{,}443228" not in trace
    assert len(calls) >= 5
    for i, (t, value) in enumerate(calls[2:5], start=1):
        step = trace.split(f"$s_{i}" if i > 1 else r"s_1 \approx", 1)[1].split("g(s_", 1)[0]
        assert _tex_decimal(t, 6) in step
        if i == 1:
            assert r"g(s_1) \approx +" + _tex_decimal(value, 6) in trace
        else:
            exp = -3 if i == 2 else -5
            mantissa = _tex_decimal(value * 10 ** -exp, 4)
            sign = "+" if value > 0 else ""
            assert rf"g(s_{i}) = {sign}{mantissa}\cdot 10^{{{exp}}}" in trace


def test_cp2_karp_flatt_uses_given_times_before_rounding():
    path = ROOT / "docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json"
    data = json.loads(path.read_text(encoding="utf-8"))["benchmarks"]
    runs = data["cp1_cp2_worker_scaling"]["cp2_strong_scaling"]
    chapter, = (CANONICAL / "band2").glob("ch22_*.tex")
    text = chapter.read_text(encoding="ascii")
    example = text.split(r"\label{bsp:II_12_karp_flatt}")[1].split(r"\end{rechenbeispiel}")[0]
    parts = example.split(r"\item ")
    assert len(parts) == 4
    assert r"\karpflatt(p)=[pT(p)-T(1)]/[(p-1)T(1)]" in parts[0]
    assert "die angegebenen Zeiten ohne Zwischenrundung" in parts[0]
    for part, (mode, workers) in zip(parts[1:], [("process", 2), ("process", 4), ("thread", 2)]):
        row, = (r for r in runs[mode]["points"] if r["workers"] == workers)
        serial, parallel = (round(1e6 * row[key]) for key in ("serial_seconds", "parallel_seconds"))
        speed = Fraction(serial, parallel)
        fraction = (workers / speed - 1) / (workers - 1)
        one, many = (f"0{{,}}{us:06d}" for us in (serial, parallel))
        denom = one if workers == 2 else rf"3\cdot {one}"
        tag = "proc" if mode == "process" else "thr"
        assert rf"T_{{\mathrm{{{tag}}}}}(1) = {one}\," in parts[0]
        assert rf"T_{{\mathrm{{{tag}}}}}({workers}) = {many}\," in parts[0]
        suffix = "" if mode == "process" else r"_{\mathrm{thr}}"
        symbol = f"S{suffix}({workers})"
        assert rf"{symbol} = \frac{{{one}}}{{{many}}} \approx " + _tex_decimal(speed, 4) in part
        efficiency = _tex_decimal(speed / workers, 4)
        if mode == "process":
            assert rf"E({workers}) = \frac{{{symbol}}}{{{workers}}} \approx {efficiency}" in part
        else:
            assert rf"E{suffix}(2)={symbol}/2\approx{efficiency}" in part
        formula = rf"\karpflatt({workers}) = \frac{{{workers}\cdot {many} - {one}}}{{{denom}}}"
        value = _tex_decimal(fraction, 4)
        assert formula + r" \approx " + value in " ".join(part.split())
        if workers == 4:
            assert value == "0{,}7363" and round(row["karp_flatt_fe"], 4) == 0.7364
            assert "ungerundeten Zeitwerten $0{,}7364$" in part


def test_ghia_observed_orders_do_not_identify_the_boundary_error_source():
    chapter, = (CANONICAL / "band3").glob("ch27_*.tex")
    text = chapter.read_text(encoding="ascii")
    section = text.split(r"\label{subsec:III_5_ghia}")[1].lstrip().split("\n\n")[0]
    assert r"1{,}05$--$1{,}16" in section
    assert r'Deckelecken-Singularit\"at und die Wandbehandlung kommen als Ursachen infrage.' in section
    assert r'Die drei RMS-Werte trennen ihre Beitr\"age nicht.' in section
    assert "wegen der Deckelecken" not in section


def test_cp2_ghia_error_decreases_monotonically_only_for_u_on_the_three_grids():
    archive = ROOT / "labs/cp2_genauigkeit/results/kavitaet_stationaer.json"
    grids = json.loads(archive.read_text(encoding="ascii"))["grids"]
    assert [g["n"] for g in grids] == [65, 129, 257]
    assert all(g["t_convective"] == 136.71875 for g in grids)
    u = [g["u_rms"] for g in grids]
    v = [g["v_rms"] for g in grids]
    assert u[0] > u[1] > u[2] and v[0] > v[1] < v[2]
    assert [round(math.log2(a / b), 2) for a, b in zip(u, u[1:])] == [1.16, 1.05]
    assert round(100 * (v[2] / v[1] - 1), 2) == 1.07

    chapter, = (CANONICAL / "band3").glob("ch27_*.tex")
    text = chapter.read_text(encoding="ascii")
    summary = text.split(r"\label{subsec:III_5_ghia}")[1].lstrip().split("\n\n")[0]
    assert r"im Mittellinienschnitt $u(0{,}5, y)$ monoton sinkt" in summary
    for g, eu in zip(grids, u):
        assert rf"${_tex_decimal(eu, 5)}$ (${g['n']}^2$" in summary
    assert r"v_{\text{rms}} = " + _tex_decimal(v[-1], 5) in summary
    experiment = text.split(r"\label{sec:III_5_experimente}")[1].lstrip().split("\n\n")[0]
    assert r"$u(0{,}5, y)$ auf allen drei Gittern dargestellt, $v(x, 0{,}5)$ nur auf dem $257^2$-Gitter" in experiment
    assert r"Nur bei $u$ sinkt der RMS-Fehler gegen Ghia" in experiment
    assert r"monoton (beobachtete Ordnung $1{,}05$--$1{,}16$)" in experiment
    assert r'Bei $v$ nimmt der Fehler zun\"achst ab und steigt von $129^2$ auf $257^2$' in experiment
    assert r"um $1{,}07\,\%$ (ungerundete Archivwerte)" in experiment
    assert r"$t^\ast = 136{,}71875$ noch $1{,}35 \cdot 10^{-6}$" in experiment
    table = text.split(r"\label{tab:III_5_ghia}")[1].split(r"\end{table}")[0]
    assert r"$u_{\text{rms}}$ vs.~Ghia & $v_{\text{rms}}$ vs.~Ghia & $m/m_0$ & Rel.~Endfenster" in table
    for g, eu, ev in zip(grids, u, v):
        n = g["n"]
        assert g["steps"] / (10 * (n - 1)) == g["t_convective"]
        assert g["approach_to_last"][-1] == [g["steps"], 0.0]
        assert g["approach_to_last"][-2][1] == g["relative_last_window"]
        ticks = f"{g['steps']:,}".replace(",", r"\,")
        window = _tex_decimal(g["relative_last_window"] * 1e6, 2)
        row = (
            rf"${n} \times {n}$ & ${_tex_decimal(eu, 5)}$ & ${_tex_decimal(ev, 5)}$ & "
            rf"${_tex_decimal(g['mass_ratio'], 5)}$ & ${window} \cdot 10^{{-6}}$ (${ticks}$ Ticks)"
        )
        assert row in table


def test_lb08_ghia_orders_match_the_profiles_and_exercise():
    spec = json.loads((QUALITY / "leitbeispiele/LB-08.json").read_text(encoding="ascii"))
    archive = ROOT / "labs/cp2_genauigkeit/results/kavitaet_stationaer.json"
    grids = json.loads(archive.read_text(encoding="ascii"))["grids"]
    assert spec["system_diagram"]["primary_figure"] == "fig_III_05_cp2_cavity_study"
    assert [g["n"] for g in grids] == [65, 129, 257]
    u = [g["u_rms"] for g in grids]
    v = [g["v_rms"] for g in grids]
    assert v[0] > v[1] < v[2]
    orders = [f"{math.log2(x / y):.3f}" for x, y in zip(u, u[1:])]
    assert orders == ["1.161", "1.047"]
    progression = spec["learning_progression_14_stages"]["10_numerical_verification"]
    pair = " and ".join(orders)
    sequence = " to ".join(f"{g['u_rms']:.5f} ({g['n']}^2)" for g in grids)
    criterion, = (s for s in spec["verification_criteria"] if "Ghia" in s)
    assert criterion == (
        f"Ghia (1982) u(0.5, y) RMS errors decrease from {sequence}, with observed orders {pair}. "
        "The v(x, 0.5) RMS error rises on the last refinement."
    )
    assert progression.startswith(f"Observed u RMS orders of {pair} against Ghia (1982), nonmonotone v RMS error,")
    solution = (CANONICAL / "appendices/appE_band3_p1_loesungen.tex").read_text(encoding="ascii")
    exercise = solution.split(r"\label{sol:III_5_2}")[1].split(r"\end{align*}")[0]
    for e in u:
        assert _tex_decimal(e, 5) in exercise
    for i, (x, y) in enumerate(zip(u, u[1:])):
        rounded = math.log2(round(x, 5) / round(y, 5))
        assert f"{rounded:.3f}" == orders[i]
        assert rf"p_{{{i+1}{i+2}}}" in exercise and r"\approx " + _tex_decimal(rounded, 3) in exercise


def test_cp2_ghia_figure_describes_the_exported_panels():
    figures = ROOT / "book/figures"
    name = "fig_III_05_cp2_cavity_study"
    audit = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_text())
    record, = (r for r in audit["figures"] if r["figure_id"] == name)
    svg = ElementTree.parse(figures / "band3" / (name + ".svg"))
    labels = {"".join(t.itertext()) for t in svg.findall(".//{*}text")}
    assert {"Ghia u (Re=1000)", "Ghia v (Re=1000)", "Rel. Differenz zum Endfeld [1]"} <= labels
    assert {t for t in labels if t.startswith("D2Q9 ")} == {
        "D2Q9 65\xb2: u(0,5; y)", "D2Q9 129\xb2: u(0,5; y)",
        "D2Q9 257\xb2: u(0,5; y)", "D2Q9 257\xb2: v(x; 0,5)",
    }
    assert {f"Gitter {n}\xd7{n}" for n in (65, 129, 257)} <= labels
    chapter, = (CANONICAL / "band3").glob("ch27_*.tex")
    caption, = (line for line in chapter.read_text(encoding="ascii").splitlines() if name + ".pdf" in line)
    assert r"\Rey=1000" in caption and "{fig:III_05}" in caption
    assert record["figure_type"] == "Scientific result plots"
    assert record["concept"] == (
        "CP2 D2Q9 centerline velocities against Ghia at Re=1000 and the approach to each grid's final field"
    )
    assert record["didactic_purpose"] == (
        "Compare u on the 65^2, 129^2 and 257^2 grids and v on the 257^2 grid with the Ghia profiles. "
        "Distinguish spatial errors from the relative difference to each grid's final field over time."
    )


def test_cp2_ghia_print_dimensions_follow_the_exported_pdf():
    figures = ROOT / "book/figures"
    name = "fig_III_05_cp2_cavity_study"
    pdf = (figures / "band3" / (name + ".pdf")).read_bytes()
    # This single-page Matplotlib export has one explicit zero-origin MediaBox.
    box, = re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", pdf)
    dimensions = tuple(f"{float(value):.2f}" for value in box)
    for filename in ("figure_registry.csv", "figure_registry_band3.csv"):
        content = (figures / filename).read_text(encoding="ascii")
        row, = (r for r in csv.DictReader(content.splitlines()) if r["figure_id"] == name)
        assert (row["print_width_pt"], row["print_height_pt"]) == dimensions


def test_hankel_and_pcm_no_use_the_primary_arxiv_category():
    bibliography = (CANONICAL / "bib_band3.bib").read_text(encoding="ascii")
    # The first subject on each abstract page is primary even if cs.LG is also listed.
    for key, identifier, subject in (
        ("barman2026hno", "2611.13989", "physics.flu-dyn"),
        ("zhou2026pcmno", "2611.19753", "stat.ML"),
    ):
        entries = re.findall(
            r"^@article\{" + key + r",\s*(.*?)^\}", bibliography, re.MULTILINE | re.DOTALL
        )
        assert len(entries) == 1, key
        for field, expected in (("eprint", identifier), ("primaryClass", subject)):
            values = re.findall(
                r"^\s*" + field + r"\s*=\s*\{([^}]+)\}", entries[0], re.IGNORECASE | re.MULTILINE
            )
            assert values == [expected], key


def test_crane_impulse_keeps_the_finite_time_remainder():
    from decimal import Decimal, localcontext

    chapter = (CANONICAL / "band2/ch17_qss_hoeherer_ordnung.tex").read_text(encoding="ascii")
    section = chapter.split(r"\label{subsec:II_7_c13_qss_vergleich}", 1)[1].split(r"\begin{table}", 1)[0]
    # The actuator starts at zero and approaches 160 N with time constant 1/4 s.
    with localcontext() as ctx:
        ctx.prec = 50
        pulse = Decimal(-800) * (7 - 4)
        drive = 160 * (15 - (1 - Decimal(-60).exp()) / 4)
        assert 0 < drive - 2360 < Decimal("4e-25")
        assert pulse + drive > -40
    assert r"160\left(15 - \frac{1 - \mathrm{e}^{-60}}{4}\right) \approx 2360\unit{N\cdot s}" in section
    assert r"(-800\unit{N})\cdot(7 - 4)\unit{s} = -2400\unit{N\cdot s}" in section
    assert r'liegt um $40\,\mathrm{e}^{-60}\unit{N\cdot s}$ \"uber dem gerundeten Wert' in section
    assert r"\approx -40\unit{N\cdot s}" in section
    assert r"\approx -16{,}129665\unit{N\cdot s}" in section
    assert r"x_c(15) \approx -47{,}644422\unit{m}" in section
    assert r"\alpha(15) \approx -0{,}095794\unit{rad}" in section
    assert r"f_c(15) \approx 160{,}0\unit{N}" in section


def _check_operator_pdf_legend(svg):
    # These one-page Matplotlib exports have a single compressed page stream.
    # Check actual text positions as well as the two manifest digests.
    import zlib

    pdf = svg.with_suffix(".pdf").read_bytes()
    obj, = re.findall(rb"/Contents (\d+) 0 R", pdf)
    stream, = re.findall(
        rb"\n" + obj + rb" 0 obj\n<< [^\n]*/Filter /FlateDecode >>\nstream\n", pdf
    )
    decoder = zlib.decompressobj()
    page = decoder.decompress(pdf.split(stream, 1)[1], 1024 * 1024)
    assert decoder.eof
    root = ElementTree.fromstring(svg.read_bytes())
    # 168 mm text width, 0.04 inch padding per side (book/figures/style.py).
    scale = 168 / 25.4 * 72 / 960
    for prefix in ("Eingabe / ", "Optional / Lit."):
        text, = (t for t in root.findall("{*}text") if t.text.startswith(prefix))
        position, = re.findall(
            rb"1 0 -?0 1 ([\d.]+) [\d.]+ cm\nBT\n/[^\n]+\n0 0 Td\n\[ \("
            + re.escape(prefix.encode("utf-16-be")), page,
        )
        expected = 0.04 * 72 + float(text.get("x")) * scale
        assert abs(float(position) - expected) < 0.01, svg.name


def test_pcm_figure_uses_the_caption_for_the_projection_reference():
    name = "fig_III_NO_PCM_lit_v11"
    folder = ROOT / "book/figures/band3"
    svg = folder / (name + ".svg")
    texts = list(ElementTree.fromstring(svg.read_bytes()).itertext())
    generator = (folder / "generate_band3_v11_figures.py").read_text(encoding="ascii")
    builder, = (
        fn for fn in ast.parse(generator).body
        if isinstance(fn, ast.FunctionDef) and fn.name == "build_pcm_lit"
    )
    strings = [
        n.value for n in ast.walk(builder)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]
    for labels in (strings, texts):
        subtitle, = (s for s in labels if "metrische Retraktion" in s)
        assert "Tangentialraum" in subtitle and "KEIN lokaler Benchmark" in subtitle
        assert not re.search(r"\d+\.\d+", subtitle)
        assert any("arXiv:2611.19753 Preprint 2026" in s for s in labels)
        assert all("bis Peer-Review" not in s for s in labels)
    chapter = (CANONICAL / "band3/ch31_fehler_ood_uq_hybrid.tex").read_text(encoding="ascii")
    chapter = re.sub(r"(?<!\\)%.*", "", chapter)
    caption, = (line for line in chapter.splitlines() if name + ".pdf" in line)
    assert caption.lstrip().startswith(r"\bookfigure")
    assert r"\glref{eq:III_9_lagrange_proj}" in caption
    assert chapter.count(r"\label{eq:III_9_lagrange_proj}") == 1
    equations = re.findall(r"\\begin\{equation\}(.*?)\\end\{equation\}", chapter, re.DOTALL)
    eq, = (s for s in equations if r"\label{eq:III_9_lagrange_proj}" in s)
    assert r"\statevec{u}^\star =" in eq and r"\bigr)^\dagger" in eq
    trace = ROOT / "docs/quality/grand_revision/traceability"
    records = []
    for path in (trace / "manifests/m11_fig_v11.json", trace / "manifest_index.json"):
        row, = (r for r in json.loads(path.read_bytes())["records"] if r.get("figure_id") == name)
        records.append(row)
        assert row["config_sha256"] == hashlib.sha256(generator.encode("ascii")).hexdigest()
        assert row["data_sha256"] != row["previous_producer_record"]["base_pdf_sha256"]
        assert row["svg_sha256"] == hashlib.sha256(svg.read_bytes()).hexdigest()
        assert row["data_sha256"] == hashlib.sha256(svg.with_suffix(".pdf").read_bytes()).hexdigest()
    assert records[0] == records[1]
    _check_operator_pdf_legend(svg)


def _band3_legend_diagrams():
    folder = ROOT / "book/figures/band3"
    paths = sorted(folder.glob("fig_III_08_*_architecture_v11.svg"))
    assert len(paths) == 10
    paths.extend(folder / f"fig_III_NO_{key}_lit_v11.svg" for key in ("DPOT", "PCM"))
    return paths, folder / "fig_III_11_mpc_receding_horizon_sampling_v11.svg"


def _check_legend_row(path, advances, offset):
    # DejaVu Sans advances at 16 SVG units, rounded up. PDF text uses a different scale.
    root = ElementTree.fromstring(path.read_bytes())
    assert root.get("font-family").split(",")[0] == "DejaVu Sans"
    left, top, width, height = map(int, root.get("viewBox").split())
    assert (left, top, width) == (0, 0, 960) and height in (480, 660)
    y = height - (32 if height == 480 else 28)
    labels = [t for t in root.findall("{*}text") if float(t.get("y")) == y]
    keys = [
        r for r in root.findall("{*}rect")
        if float(r.get("y")) == y - 9 and float(r.get("height")) == 18
    ]
    assert [t.text for t in labels] == list(advances), path.name
    end = 0
    for key, label in zip(keys, labels, strict=True):
        x = float(key.get("x"))
        assert x >= end + 5 and float(key.get("width")) == 20, path.name
        assert float(label.get("x")) == x + offset, path.name
        assert float(label.get("font-size")) == 16 and label.get("text-anchor") == "start"
        assert label.get("font-weight", "normal") == "normal"
        end = x + offset + advances[label.text]
    assert end <= width - 5, path.name


def test_operator_legend_fits_the_svg_viewport():
    advances = {
        "Eingabe / Feld": 113, "Lernbar (Train)": 118, "Fixe Physik / Norm": 147,
        "Ausgabe / UQ": 110, "Optional / Lit. (gestr.)": 171,
    }
    paths, _ = _band3_legend_diagrams()
    for path in paths:
        _check_legend_row(path, advances, 28)


def test_crane_legend_fits_the_svg_viewport():
    advances = {
        "Exakter Puls / Ziel x_ref": 189, "3s-ZOH / W\u00e4chter (gestr.)": 205,
        "MPC (N=25) / 6D-Beobachter": 234, "Anlage C13 / u_app, y_k": 193,
    }
    _, path = _band3_legend_diagrams()
    _check_legend_row(path, advances, 26)


def _band3_layout_svg(part):
    file = ROOT / "book/figures/band3" / f"fig_III_{part}_v11.svg"
    return ElementTree.fromstring(file.read_bytes())


def _svg_bounds(rect):
    x, y, w, h = (float(rect.get(k)) for k in ("x", "y", "width", "height"))
    pad = float(rect.get("stroke-width", 0)) / 2
    return x - pad, y - pad, x + w + pad, y + h + pad


def test_band3_label_backgrounds_clear_neighboring_frames():
    for part, labels in (
        ("01_evidence_gates_error_budget", {"Nein"}),
        ("06c_cmb_timewarp_parallel", {"Lookahead L"}),
        ("08_uno_architecture", {"c2=2c1", "bilinear + cat 3c1"}),
        ("08_uqno_architecture", {"q_hat"}),
        ("11_mpc_receding_horizon_sampling", {"u_app"}),
    ):
        root = _band3_layout_svg(part)
        found = set()
        for i, backing in enumerate(root):
            if "_tbg_" not in backing.get("id", ""):
                continue
            label = root[i + 1]
            assert label.tag.endswith("}text")
            found.add(label.text)
            a, b, c, d = _svg_bounds(backing)
            assert a < float(label.get("x")) < c and b < float(label.get("y")) < d
            for frame in root.findall("{*}rect"):
                if frame.get("stroke", "none") == "none" or "_tbg_" in frame.get("id", ""):
                    continue
                x, y, u, v = _svg_bounds(frame)
                # A label can be inside the surrounding lane, clear of its stroke.
                pad = float(frame.get("stroke-width"))
                if x + pad < a and c < u - pad and y + pad < b and d < v - pad:
                    continue
                assert c < x or u < a or d < y or v < b, (part, label.text)
        assert labels <= found


def test_measurement_tree_rejection_link_clears_its_badge():
    svg = _band3_layout_svg("01_dp_policy_tree")
    title, = (t for t in svg.findall("{*}text") if t.text == "ABGELEHNT")
    tx, ty = float(title.get("x")), float(title.get("y"))
    badge, = (
        _svg_bounds(r) for r in svg.findall("{*}rect")
        if float(r.get("height")) == 24 and float(r.get("y")) + 12 == ty
    )
    reject, = (p for p in svg.findall("{*}polyline") if p.get("marker-end") and p.get("stroke-dasharray"))
    _, bend, tip = reject.get("points").split()
    x, y = map(float, tip.split(","))
    assert badge[0] < tx < badge[2] < x - 6 and float(bend.split(",")[0]) == x
    assert y == ty == 344 and x < 930


def test_c10_microstep_grid_stays_outside_state_boxes():
    svg = _band3_layout_svg("03_des_microsteps_waitfor")
    boxes = [_svg_bounds(r) for r in svg.findall("{*}rect") if float(r.get("height")) == 40]
    assert len(boxes) == 7
    rows, columns = set(), set()
    for line in svg.findall("{*}polyline"):
        points = [tuple(map(float, s.split(","))) for s in line.get("points").split()]
        if not all(x <= 474 and 118 <= y <= 294 for x, y in points):
            continue
        (x0, y0), (x1, y1) = points
        if x0 == x1:
            columns.add(x0)
        else:
            assert y0 == y1
            rows.add(y0)
        for a, b, c, d in boxes:
            assert max(x0, x1) < a or min(x0, x1) > c or max(y0, y1) < b or min(y0, y1) > d
    assert rows == {148, 206, 264} and columns == {128, 262, 402}


def test_c10_wait_arrows_preserve_the_cycle_and_clear_other_nodes():
    svg = _band3_layout_svg("03_des_microsteps_waitfor")
    labels = {
        (float(t.get("x")), float(t.get("y"))): t.text
        for t in svg.findall("{*}text") if float(t.get("x")) > 508 and re.fullmatch("[PS][0-4]", t.text)
    }
    nodes = {}
    for c in svg.findall("{*}circle"):
        center = float(c.get("cx")), float(c.get("cy"))
        nodes[labels[center]] = (center, float(c.get("r")) + float(c.get("stroke-width")) / 2)
    assert len(nodes) == len(labels) == 10

    def endpoint(point):
        name, = (k for k, (p, r) in nodes.items() if abs(math.dist(p, point) - r) < 0.02)
        return name

    edges = []
    for line in svg.findall("{*}polyline"):
        if not line.get("marker-end"):
            continue
        a, b = [tuple(map(float, s.split(","))) for s in line.get("points").split()]
        start, end = endpoint(a), endpoint(b)
        edges.append((start, end))
        wait = start.startswith("P")
        assert bool(line.get("stroke-dasharray")) == wait
        if wait:
            assert math.dist(a, b) > 30  # Show the dash pattern before the arrowhead.
        assert line.get("stroke") == ("#9A3412" if wait else "#065F46")
        dx, dy = b[0] - a[0], b[1] - a[1]
        for name, ((x, y), radius) in nodes.items():
            if name in (start, end):
                continue
            t = ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)
            t = min(1, max(0, t))
            closest = a[0] + t * dx, a[1] + t * dy
            assert math.dist((x, y), closest) > radius + 1, (start, end, name)
    expected = [(f"S{i}", f"P{i}") for i in range(5)]
    expected += [(f"P{i}", f"S{(i + 1) % 5}") for i in range(5)]
    assert sorted(edges) == sorted(expected)


def test_band3_svg_labels_clear_the_adjacent_panels_and_keys():
    def bounds(svg, y, height):
        return sorted(
            (float(r.get("x")), float(r.get("x")) + float(r.get("width")))
            for r in svg.findall("{*}rect")
            if float(r.get("y")) == y and float(r.get("height")) == height
        )

    def text_x(svg, label, anchor="start", size=16, weight="normal"):
        t, = (t for t in svg.findall("{*}text") if t.text == label)
        assert not list(t) and t.get("text-anchor") == anchor
        assert float(t.get("font-size")) == size and t.get("font-weight", "normal") == weight
        return float(t.get("x"))

    # Conservative horizontal spans for these fixed strings at the declared SVG sizes.
    c12 = _band3_layout_svg("02_c12_gap_variants")
    panel, = bounds(c12, 84, 364)
    title = text_x(c12, "Konfigurationen: Durchmesser d = 2r & Spalt g_i", weight="bold")
    assert title + 440 < panel[1] < text_x(c12, "x [m]", "end") - 44
    task = text_x(c12, "Task A (Katalog): d = 1,0 m, Spalt g_i(0) = 1,0 m", weight="bold")
    assert task + 436 < panel[1]
    c09 = _band3_layout_svg("03_des_microsteps_waitfor")
    title = text_x(c09, "C09 ZOH-Stellspannung u(t) (Treppenform)", "middle", size=16.5, weight="bold")
    assert text_x(c09, "u [V]", "end") + 5 < title - 201
    c19 = _band3_layout_svg("04_c19r_grid_peaceman")
    samples = bounds(c19, 623, 18)
    assert text_x(c19, "Feste Zentren / Dauerquelle") + 224 < samples[1][0]
    assert text_x(c19, "Peaceman r_e") + 113 < samples[-1][0]
    cp2 = _band3_layout_svg("05_cp2_stream_vorticity")
    assert text_x(cp2, "Referenz |u| / Prim\xe4rwirbel") + 213 < bounds(cp2, 623, 18)[1][0]
    sfno = _band3_layout_svg("08_sfno_architecture")
    title = text_x(
        sfno, "3. Spherical FNO (SFNO2d): Literatur-SHT vs. lokaler Prototyp",
        size=18.5, weight="bold",
    )
    assert title + 650 < bounds(sfno, 14, 32)[0][0]
    tfno = _band3_layout_svg("08_tfno_architecture")
    left, right = bounds(tfno, 130, 114)[0]
    title = text_x(tfno, "4 geteilte Faktoren", "middle", size=16.5, weight="bold")
    assert left + 90 < title < right - 90
    policy = _band3_layout_svg("01_dp_policy_tree")
    left, right = bounds(policy, 238, 86)[-1]
    stop = text_x(policy, "<= 0,30 -> Stopp Q_MM=3,45, C=0", "middle")
    assert left + 146 < stop < right - 146
    fno = _band3_layout_svg("08_fno_architecture")
    left, right = bounds(fno, 488, 86)[0]
    assert left + 89 < text_x(fno, "Eingabe (B, c_in, L)", "middle", size=16.5, weight="bold") < right - 89
    uno = _band3_layout_svg("08_uno_architecture")
    left, right = bounds(uno, 182, 74)[0]
    note = text_x(uno, "enc1/dec1 setzen use_mlp=False (Identity) -> GELU(y+y)", "middle")
    assert left + 231 < note < right - 231

    # The opaque backing is wider than the glyphs. It must clear the dashed frame.
    frame, = (
        r for r in uno.findall("{*}rect")
        if r.get("stroke-dasharray") and float(r.get("y")) == 182
    )
    label, = (t for t in uno.findall("{*}text") if t.text == "bilinear + cat 3c1")
    backing = uno[list(uno).index(label) - 1]
    assert backing.tag.endswith("}rect") and backing.get("fill") == "#FFFFFF"
    x, y, w, h = (float(backing.get(k)) for k in ("x", "y", "width", "height"))
    assert right + float(frame.get("stroke-width")) / 2 < x and x + w < 960
    assert y < float(label.get("y")) < y + h and w > 140
    connector, = (
        line for line in uno.findall("{*}polyline")
        if line.get("points").endswith("833.00,190.00")
    )
    _, bend, tip = connector.get("points").split()
    cx, bottom = map(float, bend.split(","))
    tx, top = map(float, tip.split(","))
    assert top < y < y + h < bottom
    assert x + w / 2 == text_x(uno, label.text, "middle") == cx == tx


def test_band3_legend_outputs_match_their_producer_and_both_manifests():
    paths, crane = _band3_legend_diagrams()
    trace = ROOT / "docs/quality/grand_revision/traceability"
    sources = (trace / "manifests/m11_fig_v11.json", trace / "manifest_index.json")
    manifests = [json.loads(p.read_bytes())["records"] for p in sources]
    producer = crane.with_name("generate_band3_v11_figures.py")
    for svg in paths:
        _check_operator_pdf_legend(svg)
    for part in ("01_dp_policy_tree", "01_evidence_gates_error_budget", "02_c12_gap_variants",
                 "03_des_microsteps_waitfor", "04_c19r_grid_peaceman", "05_cp2_stream_vorticity",
                 "06c_cmb_timewarp_parallel"):
        paths.append(crane.with_name(f"fig_III_{part}_v11.svg"))
    for svg in [*paths, crane]:
        matches = [[r for r in rows if r.get("figure_id") == svg.stem] for rows in manifests]
        assert len(matches[0]) == 1 and matches[0] == matches[1], svg.stem
        record, = matches[0]
        for field, asset in (("data", svg.with_suffix(".pdf")), ("svg", svg), ("config", producer)):
            assert record.get(field + "_path") == asset.relative_to(ROOT).as_posix(), svg.stem
            assert record.get(field + "_sha256") == hashlib.sha256(asset.read_bytes()).hexdigest(), svg.stem
