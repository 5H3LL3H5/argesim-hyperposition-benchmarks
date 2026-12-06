# ME08: wissenschaftliche QSS-Korrektur – Chatprotokoll und AGY-Handoff

Datum: 2026-12-06. Quelle: [PR #109, Codex-Review](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/109#discussion_r4816286733).
Ursprünglich untersuchter Head: 3420472729e9c6ee1ce5c89c04d05d0147a617e2.
Handoff-Basis: be19743ef2118efee6b850cd3102c0320a1b5dae (PR #109, rev/m10-math-didactics).
Status: historische Gegenrechnung bestätigt; aktueller Head enthält bereits den zentralen Taylor-Fix, weitere unabhängige Abnahme ausstehend.

Dieses Markdown-Dokument überträgt den fachlichen Chatinhalt einschließlich Herleitung, Ergebnissen, Testanforderungen und Integrationshinweisen. Es ist kein byteidentischer Export der Chat-Oberfläche. Lokale ZIP-, Patch- und Diagrammdateien werden durch diesen Dokumentationscommit nicht automatisch mitveröffentlicht.

## 1. Auftrag (Christian)

> Korrigiere die wissenschaftliche QSS-Studie ME08 in ARGESIM-PR #109. Quelle: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/109#discussion_r4816286733. Meine unabhängige Gegenrechnung auf Head 3420472729e9c6ee1ce5c89c04d05d0147a617e2 ergibt für QSS2 mit ΔQ=0,01 beim zweiten Ereignis |x−q|=0,0084737525. Prüfe aktuelle Korrekturen, leite konsistente Taylor-Updates her, erstelle ausführbare Invariantentests und wiederhole die Skalierungsstudie. Liefere korrigierte Lehrbuchpassagen, Diagramme und einen lokalen Patch. Keine Repository-Änderungen.

Nach Abschluss der lokalen Analyse wurde ausdrücklich die Veröffentlichung dieses Markdown-Handoffs auf einem separaten Branch und die Ankündigung auf Board #107 und PR #109 freigegeben. Keine Änderung an main oder am PR-Branch, kein Merge.

## 2. Historischer Befund und aktuelles Delta

Im alten run.py wurden nach eigenen Ereignissen die Ableitungen aus dem alten Polynom übernommen, obwohl sich die quantisierte Variable und damit die RHS ändern. Die Potenzformel für die Ereigniszeit setzt jedoch voraus, dass die niedrigeren Koeffizienten von x und q übereinstimmen. Auch QSS3 war betroffen.

Datei: labs/_mini_experiments/me08_quantization_accuracy/run.py.

Historisch dokumentierten README und contract.json einen 16-fachen Sweep bei T=1, während run.py einen 64-fachen Sweep bei T=3 ausführte.

**Neuprüfung unmittelbar vor Veröffentlichung:** Im aktuellen PR-Head be19743ef2118efee6b850cd3102c0320a1b5dae (run.py Blob 833e68045ecb3e3106f8ac1fc7aa38d9e2f677dd) ist bereits folgende konsistente Ableitungsinitialisierung vorhanden:

    q[0] = x0
    q[1] = -q[0] if order >= 2 else 0.0
    q[2] = -q[1] if order >= 3 else 0.0

Damit ist die zentrale historische Fehlerursache im skalaren Zerfallscode auf Quelltextebene adressiert. Nicht erneut blind den historischen Patch anwenden. Im gelesenen aktuellen run.py fehlen weiterhin die expliziten all-order Band-/Randinvarianten und die harte Fehlerbehandlung beim ausgeschöpften Ereignisbudget; der Integratorkettentest zählt weiterhin die terminale Auswertung als Ereignis. README/Vertrag/Prüfsummen und übrige Release-Artefakte am aktuellen Head gesondert prüfen. Die nachfolgenden lokalen Messungen stammen aus der ursprünglichen unabhängigen Untersuchung, nicht aus einer neuen Ausführung des aktuellen PR-Heads.

## 3. Vollständige mathematische Herleitung für Band II, Kapitel II.7

Betrachte das skalare Testproblem

$$
\dot y=-ay,\quad y(0)=1,\quad a>0,\quad y(t)=e^{-at}.
$$

Die kontinuierliche QSS-Näherung erfüllt segmentweise $\dot x=-aq$; am eigenen Ereignis $t_k$ bleibt $x_k=x(t_k)$ stetig. Sei $\tau=t-t_k$, $p$ die Ordnung und

$$
q(\tau)=\sum_{j=0}^{p-1}b_j\tau^j,\qquad
x(\tau)=\sum_{j=0}^{p}c_j\tau^j.
$$

Koeffizientenvergleich der rechten Seite liefert $c_0=x_k$ und

$$
c_{j+1}=-\frac{a}{j+1}b_j,\qquad 0\le j<p.
$$

Damit die Terme niedriger Ordnung im Differenzpolynom verschwinden, wird das Meldepolynom nach dem Ereignis konsistent mit der **neuen** RHS aufgebaut:

$$
b_0=x_k,\qquad b_j=-\frac{a}{j}b_{j-1},\quad 1\le j<p.
$$

Somit $b_j=c_j=x_k(-a)^j/j!$ für $j<p$ und $c_p=x_k(-a)^p/p!$.

| Ordnung | Meldepolynom bei a=1 | Kontinuierliches Polynom bei a=1 |
|---|---|---|
| QSS1 | $x_k$ | $x_k(1-\tau)$ |
| QSS2 | $x_k(1-\tau)$ | $x_k(1-\tau+\tau^2/2)$ |
| QSS3 | $x_k(1-\tau+\tau^2/2)$ | $x_k(1-\tau+\tau^2/2-\tau^3/6)$ |

Es folgt in reeller Arithmetik:

$$
x(\tau)-q(\tau)=\frac{x_k(-a\tau)^p}{p!},\qquad
\tau_*=\frac{1}{a}\left(\frac{p!\Delta Q}{|x_k|}\right)^{1/p}.
$$

Bei $x_k=0$ verbleibt die skalare Lösung bei null; kein weiteres internes Ereignis erforderlich. Die Endauswertung ist kein Ereignis.

**Gültigkeitsgrenze:** Dies ist die konsistente skalare Taylor-Neustartvariante. Für allgemeine gekoppelte oder nichtlineare QSS-Systeme bzw. tangentiale Updates können mehrere Koeffizienten des Differenzpolynoms ungleich null sein. Dann ist die früheste positive Wurzel des vollständigen Differenzpolynoms gegen beide Bandgrenzen zu bestimmen. Das Experiment ersetzt keine Prüfung des allgemeinen Solvers.

### Globale Fehlerschranke

Mit $e=x-y$, $r=x-q$ folgt $\dot e=-ae+ar$, $e(0)=0$. Variation der Konstanten ergibt

$$
e(t)=a\int_0^t e^{-a(t-s)}r(s)\,\mathrm ds.
$$

Aus $|r(s)|\le\Delta Q$ folgt für **alle** drei Ordnungen

$$
|e(t)|\le \Delta Q(1-e^{-at}).
$$

Dies ist eine obere Schranke $O(\Delta Q)$, keine Behauptung exakter Proportionalität und kein Fehler $O(\Delta Q^p)$.

### Asymptotische Ereignisskalierung einschließlich Vorfaktor

Für festes T und a=1 ergibt die inverse lokale Segmentdauer eine Riemannsumme. Wegen $x\to e^{-t}$ und des verschwindenden Endsegmentbeitrags gilt bei $\Delta Q\to0$

$$
N(\Delta Q)\Delta Q^{1/p}\longrightarrow
\frac{1}{(p!)^{1/p}}\int_0^T e^{-t/p}\,\mathrm dt
=\frac{p(1-e^{-T/p})}{(p!)^{1/p}}.
$$

Ereignisanzahl ist weder Laufzeitmessung noch Speedup. Ganzzahlige Ereigniszahlen und die abgeschnittene Endauswertung erklären endliche Abweichungen.

## 4. Gegenbeispiel QSS2: zweites Ereignis, ΔQ=0,01

Erstes Ereignis: $h_1=\sqrt{0.02}$, $x_1=1-h_1+0.01=0.86857864376269$.

Alte Steigung: $b_1^\mathrm{alt}=-1+h_1=-0.85857864376269$.
Neue konsistente Steigung: $b_1^\mathrm{neu}=-x_1$.

Im alten zweiten Segment ergibt sich

$$
r_\mathrm{alt}(\tau)=(-x_1-b_1^\mathrm{alt})\tau-\frac{b_1^\mathrm{alt}}{2}\tau^2.
$$

Die alte Ereignisformel verwendet $h_2^\mathrm{alt}=\sqrt{2\Delta Q/|b_1^\mathrm{alt}|}$, obwohl der lineare Restterm nicht null ist. Einsetzen ergibt $|r_\mathrm{alt}(h_2^\mathrm{alt})|=0.008473752530138112$, also 15,26 % unter dem Sollwert. Konsistent ist $h_2^\mathrm{neu}=\sqrt{2\Delta Q/x_1}$ und $|r_\mathrm{neu}(h_2^\mathrm{neu})|=0.01$.

QSS3 zeigte beim alten Sweep für ΔQ=0,01 einen maximalen Bandquotienten von etwa 1,37052668: 37,05 % Überschreitung. Die reine Ereigniszahlprüfung erfasste dies nicht.

## 5. Lokal wiederholte Skalierungsstudie

T=3, a=1, x(0)=1, vier Quanten; zusätzliche QSS1-Kontrollpunkte bei T=1, ΔQ=0,04 und 0,02. Der ursprüngliche Chat berichtete verifizierte SHA-256-Prüfsummen des historischen Labors, isolierte Ausführung von Original und unabhängiger Korrektur und 12/12 Sweep-Kombinationen.

| ΔQ | QSS1 Ereignisse | QSS2 Ereignisse | QSS3 Ereignisse |
|---:|---:|---:|---:|
| 0.01 | 95 | 11 | 5 |
| 0.0025 | 380 | 22 | 8 |
| 0.000625 | 1520 | 44 | 12 |
| 0.00015625 | 6081 | 88 | 19 |

Alle zwölf Ereigniszahlen waren alt und neu identisch. **Ein grüner Skalierungstest allein ist kein Nachweis korrekter Taylor-Updates.**

| Methode | Quotient fein/grob | Exponent log(Quotient)/log(64) | Theorie |
|---|---:|---:|---:|
| QSS1 | 64.010526 | 1.00004 | 1 |
| QSS2 | 8 | 0.5 | 0.5 |
| QSS3 | 3.8 | 0.32100 | 1/3 |

Korrigierte absolute Endpunktfehler (gerundet):

| ΔQ | QSS1 | QSS2 | QSS3 |
|---:|---:|---:|---:|
| 0.01 | 4.585e-3 | 2.916e-3 | 2.173e-3 |
| 0.0025 | 1.178e-3 | 7.521e-4 | 6.120e-4 |
| 0.000625 | 2.967e-4 | 1.921e-4 | 1.343e-4 |
| 0.00015625 | 7.422e-5 | 4.864e-5 | 3.640e-5 |

Historischer QSS3-Endfehler bei ΔQ=0,0025: 1.4204e-5, ca. Faktor 43 kleiner als die korrigierte Variante. Dieser historische Wert ist kein belastbarer Genauigkeitsnachweis des konsistenten Verfahrens.

Für die Buchgrafiken: (1) doppeltlogarithmisch N gegen ΔQ mit theoretischem Vorfaktor, (2) Endpunktfehler alt/neu und analytische Schranke, (3) zweites QSS2-Ereignis mit den beiden obigen Restpolynomen und horizontaler Schwelle ΔQ. Daten und Formeln oben erlauben Neuerzeugung. Lokal waren PNG/SVG erstellt; binäre Dateien sind nicht Teil dieses Markdown-Commits.

## 6. Ausführbarer unabhängiger Referenzkern (Standardbibliothek)

Der folgende Code ist eine kompakte Rekonstruktion des lokal getesteten mathematischen Ansatzes, nicht der byteidentische ursprüngliche Patch. Als eigenständige Referenz speichern und mit Python 3 ausführen; für die endgültige Abnahme muss die tatsächliche ME08-Implementierung instrumentiert und gegen diese Referenz geprüft werden.

~~~python
import math

def poly(c, t):
    return math.fsum(v*t**j for j, v in enumerate(c))

def segments(p, dq, T, max_events=20000):
    if p not in (1, 2, 3) or not math.isfinite(dq) or dq <= 0:
        raise ValueError("invalid p or dq")
    if not math.isfinite(T) or T < 0:
        raise ValueError("invalid horizon")
    if max_events < 0:
        raise ValueError("invalid budget")
    t, x, n = 0.0, 1.0, 0
    while t < T:
        q = tuple(x*(-1)**j/math.factorial(j) for j in range(p))
        c = (x, *(-v/j for j,v in enumerate(q, 1)))
        h = (dq/abs(c[-1]))**(1/p) if c[-1] else math.inf
        event = h < T-t and t+h < T
        h = h if event else T-t
        if h <= 0 or t+h <= t:
            raise ArithmeticError("time did not advance")
        if event and n >= max_events:
            raise RuntimeError("event budget exhausted")
        yield t, h, c, q, event
        x = poly(c, h)
        if not math.isfinite(x):
            raise ArithmeticError("nonfinite state")
        if not event:
            return
        t += h
        n += 1

def check(p,dq,T):
    t, x, n = 0.0, 1.0, 0
    for start,h,c,q,event in segments(p,dq,T):
        assert abs(start-t) < 2e-13
        assert abs(c[0]-x) < 2e-13
        for j in range(p):
            assert abs(c[j]-q[j]) < 2e-14
            assert abs((j+1)*c[j+1]+q[j]) < 2e-14
        for f in (0,.25,.5,.75,1):
            u = f*h
            xx,qq = poly(c,u),poly(q,u)
            assert abs(xx-qq) <= dq+2e-14
            assert abs(xx-math.exp(-(start+u))) <= dq*(-math.expm1(-(start+u)))+2e-13
        x,t = poly(c,h),start+h
        if event:
            assert abs(abs(x-poly(q,h))-dq) < 2e-14
            assert t<T
            n += 1
    assert abs(t-T) < 2e-13
    return n, abs(x-math.exp(-T))

if __name__ == "__main__":
    expected = ((95,380,1520,6081),(11,22,44,88),(5,8,12,19))
    for p in (1,2,3):
        data = [check(p,dq,3.) for dq in (.01,.0025,.000625,.00015625)]
        assert tuple(n for n,e in data)==expected[p-1]
        print(p, data)
    dq=.01
    h1=math.sqrt(2*dq)
    x1=1-h1+dq
    b=-1+h1
    h2=math.sqrt(2*dq/abs(b))
    assert abs(abs((-x1-b)*h2-b*h2*h2/2)-.008473752530138112)<1e-14
    s2=list(segments(2,dq,1.))[1]
    _,h,c,q,event=s2
    assert event and abs(abs(poly(c,h)-poly(q,h))-dq)<2e-14
    try:
        list(segments(1,.01,3.,max_events=1))
    except RuntimeError:
        pass
    else:
        raise AssertionError("event budget must fail")
~~~

## 7. Integratorkette und Teststrategie

Für $s'=1$, $x'=s$, $s(0)=x(0)=0$ sind $q_s=t$, $q_x=t^2/2$ bei QSS3 exakt darstellbar. Beide Differenzpolynome verschwinden identisch. Null interne Ereignisse; terminale Auswertung ist kein Ereignis. Analytische Referenz, kein allgemeiner Solver-Nachweis.

Historischer lokaler Testbericht: 9/9 experimentinterne Checks, 5/5 unabhängige unittest-Methoden, 12/12 Sweep-Kombinationen; maximaler interner Schwellenrest 9.77e-17. Tests umfassten RHS-/Taylor-Konsistenz, Kontinuität, Randtreffer, Bandinvarianz einschließlich Zwischenwerten, globale analytische Schranke, Ereignisbudget, Terminierung, Skalierung und Polynomintegration. Die analytische Monomstruktur beweist die Bandinvarianz zwischen Ereignissen; Stichproben allein wären kein vollständiger Beweis.

Weitere Regression: alte QSS3-Differenzpolynome an Segmentgrenzen und inneren stationären Punkten auswerten. Vorzeitiger Abbruch wegen Ereignisbudget darf nie als Endwert bei T ausgegeben werden.

## 8. AGY: konkrete Integrations- und Abnahmeaufgaben

- [ ] Aktuellen PR-Head pinnen, den bereits vorhandenen zentralen Taylor-Fix nicht überschreiben.
- [ ] ME08 durch tatsächliche Segmenttrace-Schnittstelle oder gleichwertige prüfbare Evidenz instrumentieren; unabhängigen Oracle gegen die tatsächlichen x-/q-Koeffizienten und Zeitpunkte prüfen.
- [ ] Gegenbeispiel am zweiten QSS2-Ereignis als Regression; QSS3-Bandüberschreitung der historischen Version als Negativkontrolle.
- [ ] Für alle Ordnungen vollständige Bandinvarianz, Randtreffer, globale Schranke und kontinuierlichen Zustandsübergang prüfen. Expliziter Fehler bei Budgeterschöpfung / fehlendem Zeitfortschritt.
- [ ] Polynomintegratorkette: null interne Ereignisse, getrennte Endauswertung.
- [ ] README, contract.json, run.py, SHA256SUMS auf denselben Sweep und dieselbe Ereignisdefinition abstimmen; Ergebnisse neu messen.
- [ ] Vollständige Herleitung aus Abschnitt 3–4 in Band II.7 (ch17_qss_hoeherer_ordnung.tex) didaktisch integrieren; geeignete Diagramme, Referenzdaten, Einschränkungen und Übungsaufgabe ergänzen. Allgemeine QSS-Engine nicht mit Spezialfall gleichsetzen.
- [ ] End-to-End-Abnahme am tatsächlichen neuen PR-Head; Release-Artefakte und Prüfsummen neu erzeugen, Provenienz und Abnahme dokumentieren. Keine historischen Signaturen übernehmen.
- [ ] Rückmeldung auf #107 und #109 mit Commit-SHA, Testkommandos, Logs, Ergebnissen und Verweis auf korrigierte Buchpassage.

## 9. Historischer lokaler Lieferumfang und Grenzen

Der vorherige Chat lieferte ARGESIM_ME08_PR109_Korrektur.zip, ME08_PR109.patch, run.py, test_pr109_me08_invariants.py, book_passage.tex, reproduce_study.py, CSV/JSON-Ergebnisse, PNG/SVG und ABNAHME.md. Im damaligen Container wurde der Patch gegen prüfsummenidentische historische ME08-Dateien und originalen Kapitelkontext geprüft; vollständiger Clone war wegen fehlender Netzwerkauflösung nicht möglich. Kein vollständiger Repository-Test, Lehrbuch-Build oder CI-Lauf.

**Abnahmeentscheidung:** Historischer Fehler unabhängig reproduziert, lokale Referenz verifiziert. Aktueller PR-Head hat den zentralen Fix bereits, aber die historische lokale Abnahme ist nicht automatisch eine Abnahme des neuen Heads. Weitere Invariantentests und vollständige Integrations-/Release-Abnahme erforderlich. Dieses Dokument ist ein eigenständiger wissenschaftlicher Handoff, kein Freigabevermerk und kein Merge-Auftrag.
