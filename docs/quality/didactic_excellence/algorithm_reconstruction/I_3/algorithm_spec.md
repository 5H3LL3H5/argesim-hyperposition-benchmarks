# Blind Algorithm Specification: I_3
Source Chapter: book/canonical/band1/ch03_mathematische_grundlagen.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Abgesicherte Brent-Dekker-Wurzelsuche mit ULP-Schutz]
\label{alg:I_3_brent}
\textbf{Eingabe:} Funktion $g$, Klammer $[a, b]$ mit $g(a)\cdot g(b) < 0$, Toleranz $\mathrm{tol} > 0$, $\mathrm{maxiter}$.\\
\textbf{Ausgabe:} Wurzel $m$ mit $\max(\abs{m - a_{\mathrm{lo}}}, \abs{a_{\mathrm{hi}} - m}) \le \mathrm{tol}$ oder \texttt{EventBracket} an der IEEE-754-Aufl\"osungsgrenze.
\begin{enumerate}
  \item Pr\"ufe $g(a) = 0$ oder $g(b) = 0$; falls $\operatorname{sgn}(g(a)) = \operatorname{sgn}(g(b))$, Fehler ausl\"osen. Ordne $(a, b)$ so, dass $\abs{g(b)} \le \abs{g(a)}$ gilt; setze $c \leftarrow a$, $d \leftarrow c$, $\mathrm{bisected} \leftarrow \mathrm{true}$.
  \item F\"ur $k = 1, \dots, \mathrm{maxiter}$:
  \begin{enumerate}
    \item Setze $(a_{\mathrm{lo}}, a_{\mathrm{hi}}) = (\min(a,b), \max(a,b))$ und $m = a_{\mathrm{lo}} + 0{,}5(a_{\mathrm{hi}} - a_{\mathrm{lo}})$.
    \item \textbf{Asymmetrischer Toleranztest:} Falls $\max(\abs{m - a_{\mathrm{lo}}}, \abs{a_{\mathrm{hi}} - m}) \le \mathrm{tol}$ (gepr\"uft gegen Rundungsartefakte), gib $m$ zur\"uck.
    \item \textbf{Aufl\"osungsgrenze:} Falls $m = a_{\mathrm{lo}}$ oder $m = a_{\mathrm{hi}}$ (benachbarte Gleitkommazahlen), gib \texttt{EventBracket}$(a_{\mathrm{lo}}, a_{\mathrm{hi}})$ zur\"uck (oder Endpunkt mit kleinerem $\abs{g}$).
    \item Berechne Kandidat $s$ per inverser quadratischer Interpolation (wenn $g(a), g(b), g(c)$ paarweise verschieden) bzw.\ Sekante; pr\"ufe, ob $s$ streng zwischen $b$ und $b + 0{,}75(a-b)$ liegt und hinreichend schrumpft. Sonst setze $s \leftarrow m$ (Bisektion).
    \item Werte $g(s)$ aus und aktualisiere $(a, b, c, d)$ so, dass $g(a)\cdot g(b) < 0$ und $\abs{g(b)} \le \abs{g(a)}$ erhalten bleiben.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

