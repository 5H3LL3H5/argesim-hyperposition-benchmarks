# Mathematical Prerequisites: III_1

## Prerequisite Block 1
```latex
\begin{definitionbox}[F\"unfstufige Evidenzstufen (Evidence Gates)]
\label{def:III_1_evidence_gates}
Ein Modell oder L\"oserlauf wird genau einer von f\"unf streng geordneten Evidenzstufen zugeordnet:
\begin{enumerate}
  \item \texttt{CATALOGED}: Das Problem ist samt mathematischer Gleichung, Parametern und Literaturquelle registriert.
  \item \texttt{SPECIFIED}: Anfangsbedingungen, Integrationsintervall, Ereignispr\"adikate und auszuwertende Zielgr\"o{\ss}en $Q_1, \dots, Q_m$ liegen eindeutig vor.
  \item \texttt{IMPLEMENTED}: Das Modell ist in reiner Kern-Trennung (Modellgleichungen getrennt vom Zeitschritt-L\"oser) ablauff\"ahig implementiert.
  \item \texttt{VALIDATED}: Mindestens ein Referenzl\"oser (analytische L\"osung, Literaturwert oder hochaufl\"osender Kontrolllauf) reproduziert alle Zielgr\"o{\ss}en innerhalb des Toleranzbudgets.
  \item \texttt{BENCHMARK\_READY}: Mehrere L\"oserfamilien sind unter einheitlicher Hardware-, Thread- und Timeout-Kontrolle vermessen und reproduzierbar protokolliert.
\end{enumerate}
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{definitionbox}[Zweistufiges Validierungskriterium und Fehlerbudget $S$]
\label{def:III_1_budget}
Sei $Q^\ast = (Q_1^\ast, \dots, Q_m^\ast)$ der Referenzvektor und $Q = (Q_1, \dots, Q_m)$ die Kandidatenl\"osung zu den vorgegebenen Zielgr\"o{\ss}en. Die Bewertung erfolgt strikt in zwei hintereinandergeschalteten Pr\"ufschritten:
\begin{enumerate}
  \item \textbf{Strukturelles Ereignistor (\texttt{event\_mismatch})}: Diskrete Ereignisanzahl, Ereignistypen und kausale Reihenfolge m\"ussen exakt (oder innerhalb eines explizit deklarierten Schaltzeitfensters) mit der Referenz \"ubereinstimmen. Scheitert dieses Tor, wird der Lauf als \texttt{event\_mismatch} verworfen, unabh\"angig vom numerischen Zahlenabstand.
  \item \textbf{Normiertes Fehlerbudget}: F\"ur jede Zielgr\"o{\ss}e~$j$ wird die kombinierte Schranke
  \begin{equation}
    b_j = \atol_j + \rtol_j \abs{Q_j^\ast}
    \label{eq:III_1_budget_bound}
  \end{equation}
  gebildet. Die gemeinsame \"Uberschreitungskennzahl des Laufs lautet
  \begin{equation}
    S(Q, Q^\ast) = \max_{j = 1, \dots, m} \frac{\abs{Q_j - Q_j^\ast}}{b_j}.
    \label{eq:III_1_score_S}
  \end{equation}
  Ein Lauf gilt genau dann als bestanden (\texttt{pass}), wenn das Ereignistor passiert ist und $S(Q, Q^\ast) \le 1$ erf\"ullt ist; bei $S > 1$ liegt ein Genauigkeitsverlust (\texttt{accuracy\_miss}) vor.
\end{enumerate}
\end{definitionbox}
```

## Prerequisite Block 3
```latex
\begin{definitionbox}[Pareto-Dominanz und Effizienzfront]
\label{def:III_1_pareto}
Eine Konfiguration~$A$ mit Messpaar $(T_A, S_A)$ \emph{dominiert} eine Konfiguration~$B$ mit $(T_B, S_B)$ genau dann, wenn
\begin{equation}
  T_A \le T_B, \quad S_A \le S_B \quad \text{und} \quad (T_A, S_A) \neq (T_B, S_B).
  \label{eq:III_1_pareto}
\end{equation}
Die \emph{Pareto-Front} besteht aus allen nicht-dominierten Konfigurationen; die \emph{zul\"assige Pareto-Front} schr\"ankt diese Menge auf bestandene L\"aufe mit $S \le 1$ ein.
\end{definitionbox}
```

## Prerequisite Block 4
```latex
\begin{satzbox}[Dolan--Mor\'e-Leistungsprofil]
\label{satz:III_1_dolan_more}
Sei $t_{p,s} > 0$ das gew\"ahlte Kostenma{\ss} (z.~B.~Median-Laufzeit in Millisekunden) von L\"oser~$s$ auf Problem~$p \in \mathcal{P}$, sofern $s$ das Problem~$p$ innerhalb des Fehlerbudgets ($S \le 1$) und Zeitlimits l\"ost. Die beste Zeit auf Problem~$p$ ist $t_p^\ast = \min_{s' \in \mathcal{S}} t_{p,s'}$ (\"uber alle erfolgreichen L\"oser). Das Leistungsverh\"altnis lautet
\begin{equation}
  r_{p,s} =
  \begin{cases}
    \dfrac{t_{p,s}}{t_p^\ast}, & \text{falls } s \text{ Problem } p \text{ mit } S \le 1 \text{ l\"ost}, \\[0.8em]
    +\infty, & \text{sonst.}
  \end{cases}
  \label{eq:III_1_ratio}
\end{equation}
Die kumulative Verteilungsfunktion des Leistungsprofils ist definiert durch
\begin{equation}
  \rho_s(\tau) = \frac{1}{\abs{\mathcal{P}}} \, \abs{\{\, p \in \mathcal{P} : r_{p,s} \le \tau \,\}}, \qquad \tau \ge 1.
  \label{eq:III_1_rho}
\end{equation}
Dabei gibt $\rho_s(1)$ die \emph{Siegesquote} (Anteil der Probleme, auf denen $s$ der schnellste zuverl\"assige L\"oser ist) und $\lim_{\tau \to \infty} \rho_s(\tau)$ die \emph{Robustheit} (Gesamtanteil gel\"oster Probleme aus $\mathcal{P}$) an.
\end{satzbox}
```

