# Blind Algorithm Specification: II_5
Source Chapter: book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Hybride ZOH-Taktung mit Brems-Timer und Randereignis (\texttt{C13Controller})]
\label{alg:II_5_c13_zoh}
\textbf{Eingabe:} Anfangszustand $\statevec{y}_0$, Taktzeit $\dt = 0{,}1\unit{s}$, Horizont $\tend = 60\unit{s}$, Schranken $\texttt{ForceMax} = 160\unit{N}$, $[\texttt{MinPos}, \texttt{MaxPos}] = [-5{,}0;\, 5{,}0]\unit{m}$, $\texttt{BrakeCondition} = 0{,}01\unit{N}$, $\texttt{BrakeTimeout} = 3{,}0\unit{s}$, Option \texttt{continuous\_guard}.\\
\textbf{Ausgabe:} St\"uckweise glatte Bahn $\statevec{y}(t_k)$ sowie Schaltprotokolle (\texttt{brake\_active}, \texttt{emergency\_mode}).
\begin{enumerate}
  \item Initialisiere $\statevec{y} \leftarrow \statevec{y}_0$, Beobachter $\statevec{q} \leftarrow \zero$, $f_{c,\mathrm{soll}} \leftarrow 0$, $n_{\mathrm{small}} \leftarrow 0$, $\texttt{brake} \leftarrow \mathrm{false}$, $\texttt{emerg} \leftarrow \mathrm{false}$.
  \item F\"ur jeden ZOH-Takt $k = 0, 1, \dots, \tend/\dt - 1$ ($t_k = k\dt$, $t_{k+1} = (k+1)\dt$):
  \begin{enumerate}
    \item Bestimme aktuellen Sollwert $x_{\mathrm{soll}}(t_k)$ und Lastst\"orung $f_d(t_k)$ (exakte Zeitflanken).
    \item \textbf{Notabschaltung:} Falls Diagnose aktiv und $\abs{x_c} > 5{,}0\unit{m}$ (oder Verriegelung $\texttt{emerg}$ bereits aktiv): setze $\texttt{emerg} \leftarrow \mathrm{true}$, $\texttt{brake} \leftarrow \mathrm{true}$, $f_{c,\mathrm{soll}} \leftarrow 0$, \"uberspringe Beobachteraktualisierung.
    \item \textbf{Beobachter und Stellgesetz:} Aktualisiere $\statevec{q} \leftarrow \mat{M}_{\mathrm{obs}}\statevec{q} + \statevec{D}\,x_c + \statevec{B}\,f_{c,\mathrm{soll}}$ und berechne $\mathrm{req} = \mathrm{clip}\bigl(V x_{\mathrm{soll}} - \statevec{H}\transpose\statevec{q},\; -160,\; +160\bigr)$.
    \item \textbf{Brems-Timer:} Falls $k > 0$ und $\abs{f_{c,\mathrm{soll}}} < 0{,}01$ und $\abs{\mathrm{req}} < 0{,}01$: $n_{\mathrm{small}} \leftarrow n_{\mathrm{small}} + 1$; sonst $n_{\mathrm{small}} \leftarrow 0$. Setze $\texttt{brake} \leftarrow (n_{\mathrm{small}}\dt > 3{,}0)$ und $f_{c,\mathrm{soll}} \leftarrow 0$ (falls $\texttt{brake}$) bzw.\ $\mathrm{req}$.
    \item \textbf{Segmentintegration auf $[t_k, t_{k+1}]$:} Setze $d_{c,\mathrm{akt}} \leftarrow d_{c,\mathrm{Brake}}$ (falls $\texttt{brake}$) bzw.\ $d_c$ und integriere die zustandslose RHS \texttt{c13\_nonlinear\_rhs} mit \texttt{rk45} ($\hmax \le 0{,}01\unit{s}$, $\rtol = 10^{-6}$, $\atol = 10^{-9}$). Ist \texttt{continuous\_guard} aktiviert, \"uberwache zus\"atzlich $g_{\mathrm{Not}} = \abs{x_c} - 5{,}0$ per \algref{alg:II_5_brent_ulp} im Inneren des Takts, um ein Durchschie{\ss}en zwischen zwei Abtastpunkten exakt am Rand abzufangen.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

## Algorithm Block 2
```latex
\begin{algorithmus}[Gesch\"utzte Brent--Dekker-Suche mit ULP-Schutz (\texttt{roots.py})]
\label{alg:II_5_brent_ulp}
\textbf{Eingabe:} Stetige Funktion $f$, Klammer $[a, b]$ mit entgegengesetzten Vorzeichen, Toleranz $\mathrm{tol} > 0$, Budget $N_{\max}$, Flag \texttt{return\_bracket}.\\
\textbf{Ausgabe:} Nullstelle $t_*$ oder \texttt{EventBracket} an der IEEE-754-Grenze.
\begin{enumerate}
  \item Werte $f_a \leftarrow f(a)$, $f_b \leftarrow f(b)$ aus. Falls $f_a = 0$ gib $a$, falls $f_b = 0$ gib $b$ zur\"uck. Pr\"ufe $(f_a > 0) \neq (f_b > 0)$.
  \item Falls $\abs{f_a} < \abs{f_b}$: tausche $(a, f_a) \leftrightarrow (b, f_b)$. Setze $c \leftarrow a$, $f_c \leftarrow f_a$, $d \leftarrow c$, $\mathrm{bisected} \leftarrow \mathrm{true}$.
  \item F\"ur $k = 1, \dots, N_{\max}$:
  \begin{enumerate}
    \item Ordne R\"ander $(\mathrm{lo}, f_{\mathrm{lo}}, \mathrm{hi}, f_{\mathrm{hi}}) \leftarrow (a, f_a, b, f_b)$ falls $a < b$, sonst $(b, f_b, a, f_a)$; bilde $\mathrm{mid} \leftarrow \mathrm{lo} + 0{,}5(\mathrm{hi} - \mathrm{lo})$.
    \item \textbf{Asymmetrische Toleranzpr\"ufung:} Falls $\max(\abs{\mathrm{mid}-\mathrm{lo}}, \abs{\mathrm{hi}-\mathrm{mid}}) \le \mathrm{tol}$ und exakte \texttt{Fraction}-Halbkanten $\le \mathrm{tol}$: gib $\mathrm{mid}$ zur\"uck.
    \item \textbf{IEEE-754-ULP-Schutz:} Falls $\mathrm{mid} = \mathrm{lo}$ oder $\mathrm{mid} = \mathrm{hi}$:
      gib \texttt{EventBracket(lo, hi, flo, fhi, \textquotedbl{}time\_resolution\textquotedbl{})} zur\"uck (falls \texttt{return\_bracket}), sonst den Rand mit kleinerem $\abs{f}$.
    \item Skaliere $u, v, w$ durch $S = \max(\abs{f_a}, \abs{f_b}, \abs{f_c})$ und berechne $s$ via IQI (falls $u, v, w$ paarweise verschieden) oder Sekante~\eqref{eq:II_5_iqi} (bei Division durch null: $s \leftarrow \mathrm{mid}$).
    \item Setze $\mathrm{previous} \leftarrow \abs{b - c}$ falls $\mathrm{bisected}$, sonst $\abs{c - d}$, und $g_{\mathrm{guard}} \leftarrow b + 0{,}75(a - b)$. Pr\"ufe $\mathrm{safe} := \mathrm{finite}(s) \land \mathrm{finite}(\mathrm{previous}) \land s \in (\min(b, g_{\mathrm{guard}}),\, \max(b, g_{\mathrm{guard}})) \land \abs{s - b} < 0{,}5\,\mathrm{previous} \land \mathrm{previous} > \mathrm{tol}$. Setze $\mathrm{bisected} \leftarrow \neg\mathrm{safe}$; falls $\mathrm{bisected}$: $s \leftarrow \mathrm{mid}$.
    \item Werte $f_s \leftarrow f(s)$ aus; falls $f_s = 0$ gib $s$ zur\"uck. Aktualisiere Vorg\"anger $d \leftarrow c$, $c \leftarrow b$, $f_c \leftarrow f_b$. Falls $(f_a > 0) \neq (f_s > 0)$: setze $b \leftarrow s, f_b \leftarrow f_s$; sonst $a \leftarrow s, f_a \leftarrow f_s$. Falls $\abs{f_a} < \abs{f_b}$: tausche $(a, f_a) \leftrightarrow (b, f_b)$.
  \end{enumerate}
  \item Nach $N_{\max}$ Schritten: Fehler (\texttt{IntegrationError}).
\end{enumerate}
\end{algorithmus}
```

## Algorithm Block 3
```latex
\begin{algorithmus}[Hybride Ereignislokalisierung und Laufzeitschleife (\texttt{hybrid.py})]
\label{alg:II_5_simulate_hybrid}
\textbf{Eingabe:} Modi $\{M_\sigma\}$, Startmodus $\sigma_0$, Startzustand $\statevec{x}_0$, Horizont $[\tzero, \tend]$, Solver, Ereignistoleranz $\varepsilon_{\mathrm{tol}}$, Budget $E_{\max}$.\\
\textbf{Ausgabe:} St\"uckweise Trajektorie und superdichte Ereignisliste \texttt{HybridEventRecord}.
\begin{enumerate}
  \item Setze $t \leftarrow \tzero$, $\statevec{x} \leftarrow \statevec{x}_0$, $\sigma \leftarrow \sigma_0$. Solange $t < \tend$ und nicht terminiert:
  \begin{enumerate}
    \item Integriere im Modus $M_\sigma$ ab $(t, \statevec{x})$ bis $\tend$ (oder $t + \mathrm{segment\_span}$) und rufe nach \emph{jedem akzeptierten Schritt} $[t_L, t_R]$ (\texttt{\_stop\_after\_step}) die Ereignispr\"ufung \texttt{\_step\_event} auf.
    \item \textbf{\texttt{\_locate\_event} auf einem Schritt $[t_L, t_R]$ ($\Delta t = t_R - t_L$):}
      Bilde auf $\theta \in [0, 1]$ das kubische Hermite-Polynom $\statevec{p}(\theta)$ aus $(\statevec{x}_L, \statevec{f}_L, \statevec{x}_R, \statevec{f}_R)$ (bzw.\ lineare Interpolation f\"ur \texttt{bqss1}). F\"ur jeden aktiven W\"achter $g$:
      \begin{itemize}
        \item Ist $g$ ein Koordinatenschwellwert $y_i - L$ (\texttt{StateThreshold}), bestimme mit $c_i = x_{R,i} - x_{L,i}$, $a_i = \Delta t\,f_{L,i}$, $b_i = \Delta t\,f_{R,i}$ die inneren Extrema als Wurzeln des quadratischen Ableitungspolynoms $[a_i,\; 2(3c_i - 2a_i - b_i),\; 3(a_i + b_i - 2c_i)]$ auf $(0, 1)$ (\texttt{\_unit\_interval\_roots}) und teile $[0, 1]$ dort in monotone Teilintervalle.
        \item Sonst, falls $\abs{g(t_L, \statevec{x}_L)} \le \varepsilon_{\mathrm{tol}}$ (R\"uckkehr von Schaltfl\"ache), halbiere $\mathrm{probe} \leftarrow 0{,}5, 0{,}25, \dots \ge 2^{-48}$ bis zum scharfen Vorzeichenwechsel gegen $t_R$.
        \item Auf dem fr\"uhesten Teilintervall mit gerichtetem Kreuzen (\texttt{\_crosses}) bestimme $\theta_*$ via \algref{alg:II_5_brent_ulp} mit $\mathrm{tol} = \max(10^{-14}, \varepsilon_{\mathrm{tol}})$ und melde $(t_* = t_L + \theta_*\Delta t,\, \statevec{p}(\theta_*))$.
      \end{itemize}
    \item W\"ahle aus allen Treffern den fr\"uhesten Zeitpunkt $t_*$ mit linksseitigem Zustand $\statevec{x}^- = \statevec{p}(\theta_*)$.
    \item F\"uhre $\mathrm{res} \leftarrow \mathrm{reset}(t_*, \statevec{x}^-)$ aus (erlaubt Dimensionswechsel $\dim(\statevec{x}^+) \neq \dim(\statevec{x}^-)$), bestimme neuen Modus $\sigma'$, inkrementiere den \texttt{HyperTime}-Mikroschritt $k$ bei gleicher Makrozeit $t_*$ (sonst $k = 1$), pr\"ufe Fortschritt ($t_* > t \lor \statevec{x}^+ \neq \statevec{x} \lor \sigma' \neq \sigma$) und starte ab $(t_*, \statevec{x}^+, \sigma')$ neu.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

