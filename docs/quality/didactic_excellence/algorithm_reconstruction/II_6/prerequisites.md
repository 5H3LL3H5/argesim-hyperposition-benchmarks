# Mathematical Prerequisites: II_6

## Prerequisite Block 1
```latex
\begin{definitionbox}[Atomares Parallel-DEVS-Modell]
\label{def:II_6_atomic_devs}
Ein atomares Parallel-DEVS-Modell ist ein $8$-Tupel
\begin{equation}
  \mathcal{M} = \bigl\langle X,\; Y,\; S,\; \tint,\; \textfn,\; \tcon,\; \lambda,\; \ta \bigr\rangle,
  \label{eq:II_6_atomic_devs}
\end{equation}
bestehend aus:
\begin{itemize}
  \item $X$ und $Y$: Menge der zul\"assigen Eingangs- und Ausgangswerte auf benannten Ports; das hochgestellte $b$ bezeichnet jeweils die Menge endlicher Multimengen (\emph{Bags}) $X^b, Y^b$ \"uber $X$ bzw.\ $Y$, die mehrere gleichzeitige Nachrichten b\"undeln k\"onnen,
  \item $S$: Menge der sequentiellen Zust\"ande (ohne die verstrichene Zeit $e$); zusammen mit $e \in [0, \ta(s)]$ bildet dies den Gesamtzustandsraum $Q = \{(s, e) : s \in S,\, 0 \le e \le \ta(s)\}$,
  \item $\ta : S \to \R_{\ge 0} \cup \{\infty\}$: Zeitfortschrittsfunktion (\emph{time advance}, Restlebensdauer $\sigma = \ta(s) - e$),
  \item $\lambda : S \to Y^b$: Ausgabefunktion, die \emph{unmittelbar vor} einem internen \"Ubergang bei $e = \ta(s)$ ein Multiset (\emph{Bag}) von Ausgaben erzeugt ($\lambda(s) = \emptyset$ falls keine Ausgabe ansteht),
  \item $\tint : S \to S$: interne Zustands\"ubergangsfunktion nach Ablauf von $\ta(s)$,
  \item $\textfn : Q \times X^b \to S$: externe \"Ubergangsfunktion bei Eintreffen eines nichtleeren Eingangs-Bags $x^b \in X^b$ vor Ablauf von $\ta(s)$ ($e < \ta(s)$),
  \item $\tcon : S \times X^b \to S$: \textbf{konfluente} \"Ubergangsfunktion f\"ur exakt gleichzeitiges Auftreten eines internen Ablaufs ($e = \ta(s)$) und externer Eing\"ange $x^b \neq \emptyset$.
\end{itemize}
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{definitionbox}[Gekoppeltes Parallel-DEVS-Modell]
\label{def:II_6_coupled_devs}
Ein gekoppeltes Parallel-DEVS-Netzwerk ist ein $7$-Tupel
\begin{equation}
  \mathcal{N} = \bigl\langle X,\; Y,\; D,\; \{M_d\}_{d \in D},\; \mathrm{EIC},\; \mathrm{EOC},\; \mathrm{IC} \bigr\rangle
  \label{eq:II_6_coupled_devs}
\end{equation}
mit Komponentenindexmenge $D$, atomaren (oder rekursiv gekoppelten) Parallel-DEVS-Teilmodellen $M_d = \langle X_d, Y_d, S_d, \delta_{\mathrm{int},d}, \delta_{\mathrm{ext},d}, \delta_{\mathrm{con},d}, \lambda_d, \ta_d\rangle$, externen Eingangskopplungen $\mathrm{EIC} \subseteq X \times \bigcup_{d\in D} X_d$, externen Ausgangskopplungen $\mathrm{EOC} \subseteq \bigcup_{d\in D} Y_d \times Y$ sowie internen Kopplungen $\mathrm{IC} \subseteq \bigcup_{d\in D} Y_d \times \bigcup_{j\in D} X_j$ (ohne direkte Selbstschleifen $(d, d)$ und ohne algebraische Nullzeit-Zyklen mit unendlich vielen instantanen Ausl\"osungen).
\end{definitionbox}
```

## Prerequisite Block 3
```latex
\begin{definitionbox}[\texttt{HyperTime}-Bereich und lexikografische Totalordnung]
\label{def:II_6_hypertime}
Der Zeitbereich von \texttt{HyperTime} besteht aus geordneten Paaren
\begin{equation}
  \mathcal{T}_{\mathrm{HT}} := \bigl\{ (t, k) \;\big|\; t \in \mathbb{Q}_{\ge 0},\; k \in \N_0 \bigr\}
  \qquad \text{(symbolisch geschrieben als } t + k\varepsilon \text{)},
  \label{eq:II_6_hypertime}
\end{equation}
wobei die Makrozeit $t$ als exakter rationaler Bruch (\texttt{fractions.Fraction}) und der Mikroschritt $k$ als nichtnegative ganze Zahl dargestellt werden. Auf $\mathcal{T}_{\mathrm{HT}}$ gilt die strenge lexikografische Totalordnung:
\begin{equation}
  (t_1, k_1) < (t_2, k_2)
  \quad\Longleftrightarrow\quad
  (t_1 < t_2) \;\lor\; (t_1 = t_2 \;\land\; k_1 < k_2).
  \label{eq:II_6_hyper_order}
\end{equation}
Zwei elementare Fortschrittsoperationen erhalten die Kausalit\"at:
\begin{itemize}
  \item \textbf{Infinitesimaler Mikroschritt (\texttt{after\_epsilon(m)}):} $(t, k) \mapsto (t,\, k + m)$ f\"ur $m \in \N$ ($m \ge 1$).
  \item \textbf{Endliche Verz\"ogerung (\texttt{after\_finite(delta)}):} $(t, k) \mapsto (t + \delta,\, 0)$ f\"ur $\delta \in \mathbb{Q}_{>0}$ --- ein endlicher Makroschritt setzt den Mikroschrittz\"ahler wieder auf null zur\"uck!
\end{itemize}
\end{definitionbox}
```

## Prerequisite Block 4
```latex
\begin{satzbox}[Abschluss unter Kopplung (\emph{Closure under Coupling})]
\label{satz:II_6_closure}
Jedes gekoppelte Parallel-DEVS-Modell $\mathcal{N}$ nach \defref{def:II_6_coupled_devs} ist beobachtungs\"aquivalent zu einem atomaren Parallel-DEVS-Modell $\mathcal{M}_{\mathcal{N}}$ derselben Signatur~\eqref{eq:II_6_atomic_devs}, dessen sequentieller Zustand $s_{\mathcal{N}} = \bigl\{(d, s_d, e_d)\bigr\}_{d \in D} \in S_{\mathcal{N}} = \prod_{d\in D} Q_d$ die Gesamtzust\"ande aller Teilmodelle zusammenfasst und dessen Zeitfortschritt $\ta_{\mathcal{N}}(s_{\mathcal{N}}) = \min_{d \in D} \bigl(\ta_d(s_d) - e_d\bigr)$ die kleinste verbleibende Lebensdauer aller Komponenten w\"ahlt.
\end{satzbox}
```

