# Mathematical Prerequisites: III_8

## Prerequisite Block 1
```latex
\begin{definitionbox}[Kurz\"ubersicht der zehn Operatorfamilien in Band~III und \texttt{solvers/sciml/operators.py}]
\label{def:III_8_families}
\begin{enumerate}
  \item \textbf{FNO (\texttt{FNO1d}, \texttt{FNO2d}) \cite{li2021fno}:} Punktweises Lifting, komplexe Spektralmultiplikation $\speckern_{\ell,\statevec{k}}$ bis $(k_{\max,1}, k_{\max,2})$ plus $1\times 1$-Skip und MLP-Block. Standardbasis f\"ur regelm\"a{\ss}ige Rechteckgitter.
  \item \textbf{TFNO (\emph{Tensorized FNO}, \texttt{TFNO2d}) \cite{kossaifi2024tfno}:} Faktorisiert den vierdimensionalen Gewichtstensor $\speckern_\ell \in \Cset^{c_h \times c_h \times k_{\max,1} \times k_{\max,2}}$ mittels Tucker-Zerlegung \"uber kleine Kerntensoren $\mathcal{C}$ und vier gemeinsam genutzte reelle Faktoren.
  \item \textbf{SFNO (\emph{Spherical FNO}, \texttt{SFNO2d}) \cite{bonev2023sfno}:} Ersetzt die kartesische 2D-FFT durch eine sph\"arische Harmonischen- bzw.\ (im Prototyp) separierte Legendre-Fourier-Transformation auf $(\theta, \varphi) \in (0,\pi) \times [0, 2\pi)$ auf den inneren Knoten einer zusammengesetzten Trapezregel mit verschwindenden Randgewichten ($w_{\theta_j} = \sin(\theta_j)\,\Delta\theta$, $\sin(0) = \sin(\pi) = 0$; statt Tschebyscheff-Clenshaw--Curtis oder Gau{\ss}--Legendre) in Breitenrichtung und FFT in L\"angenrichtung.
  \item \textbf{UNO (\emph{U-shaped Neural Operator}, \texttt{UNO2d}) \cite{rahman2023uno}:} Kombiniert eine U-Net-Encoder-Bottleneck-Decoder-Hierarchie (im Prototyp eine Vergr\"oberungsstufe auf halbe Gitteraufl\"osung, Skip-Verkettung) mit Spektralkonvolutionen zur Kopplung globaler und feiner Skalen.
  \item \textbf{UQNO (\emph{Uncertainty-Quantifying Neural Operator}, \texttt{UQNO2d}) \cite{ma2024uqno}:} Verzweigt den Ausgang eines FNO-Rumpfs in Erwartungswert $\hat{\mu}_\theta(x)$ und positive Skalensch\"atzung $\hat{\sigma}_\theta(x) = \mathrm{softplus}(h_\theta(x)) + 10^{-4}$ f\"ur Gau{\ss}-NLL und nachgeschaltete konforme Kalibrierung (\kapref{ch:III_9}).
  \item \textbf{FNOGNO (\texttt{FNOGNO}) \cite{li2020gno}:} Verarbeitet unregelm\"a{\ss}ige Punktwolken $\{\statevec{x}_s\}$ durch einen Radius-Graph-Kern ($\|\statevec{x}_t - \statevec{x}_s\| \le r$) auf ein regul\"ares latentes 2D-Gitter, f\"uhrt dort ein \texttt{FNO2d} aus und dekodiert auf beliebige Abfragepunkte $\{\statevec{x}_q\}$.
  \item \textbf{GINO (\emph{Geometry-Informed Neural Operator}, \texttt{GINO}) \cite{li2023gino}:} Erweitert \texttt{FNOGNO} um explizite Koordinatenmerkmale im Encoder sowie einen auf den Punktproben berechneten Abstandskanal $d_{\min}(\statevec{x}_{\mathrm{grid}}) = \min_s \|\statevec{x}_{\mathrm{grid}} - \statevec{x}_s\|_2$ auf dem latenten Gitter.
  \item \textbf{LocalNO (\emph{Local Neural Operator}, \texttt{LocalNO2d}) \cite{liu2024localno}:} Addiert in jeder Schicht zum globalen Spektralpfad einen lokalen $3\times 3$-Faltungszweig (\texttt{Conv2d} mit Replikationsrand) und einen $1\times 1$-Skip f\"ur steile lokale Gradienten.
  \item \textbf{CoDA-NO (\emph{Codomain Attention Neural Operator}, \texttt{CoDANO2d}) \cite{rahman2024codano}:} Hebt jedes physikalische Feld $u^{(v)}$ ($v = 1, \dots, V$) getrennt mit einem Variablen-Embedding in einen Codomain-Raum $\R^{d_c}$, koppelt die Variablen je Gitterpunkt mittels \emph{Multi-Head Self-Attention} und filtert r\"aumlich per Spektralkonvolution.
  \item \textbf{Physikstrukturierte und modale Operatoren (\texttt{ModalPhysicsOperator} u.\,a.):} Projizieren Felder auf exakte geometrische Eigenbasen (z.\,B.\ Sinusmoden $\modalphi_{mn} = \sin(m\pi x)\sin(n\pi y)$ bei Dirichlet-R\"andern) und propagieren die Moden mittels physikalischem Matrixexponential-Generator $\exp(T \mat{A}_{\lambda_k})$. Erg\"anzend pr\"ufen die Vorstudien (\kapref{ch:III_9}, Anhang~D) sechs erg\"anzende Transformationskerne neben dem Fourier-Basismodell (insgesamt sieben Kerne in Anhang~D): \textbf{LNO} (kausaler Laplace-Pol \cite{cao2024lno}), \textbf{WNO} (Haar-Wavelets \cite{tripura2023wno}), \textbf{HNO} (Toeplitz-Hankel-Spiegelkerne \cite{barman2026hno}), \textbf{RNO} (Radon-Sinogramme \cite{lu2025rno}), \textbf{WLNO} \cite{abid2026wlno} und \textbf{FMNO} (Fourier--Mellin \cite{alvez2026fmno}).
\end{enumerate}
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Dreiteilige Fehlerzerlegung und Parseval-Budget]
\label{satz:III_8_parseval}
Sei $G$ der (im Allgemeinen nichtlineare) L\"osungsoperator, $G_\theta$ ein gelerntes Surrogatmodell, $P_K$ die orthogonale Projektion auf die ersten $K$ Orthonormalmoden (z.\,B.\ $\sin(k\pi x/L)$ bei der Saite) und $P_{N,K}$ deren diskrete Abtastsch\"atzung aus $N+1$ Gitterpunkten. Dann gilt f\"ur jedes Eingangsprofil $a$ exakt die nichtlineare Teleskopzerlegung
\begin{equation}
  G(a) - G_\theta(P_{N,K} a)
  = \underbrace{\bigl(G(a) - G(P_K a)\bigr)}_{\text{Modenabbruch}}
  + \underbrace{\bigl(G(P_K a) - G_\theta(P_K a)\bigr)}_{\text{Lernfehler auf Moden}}
  + \underbrace{\bigl(G_\theta(P_K a) - G_\theta(P_{N,K} a)\bigr)}_{\text{Abtast-/Aliasingfehler}}.
  \label{eq:III_8_error_split}
\end{equation}
Sind $G$ bzw.\ $G_\theta$ auf dem betrachteten Bereich Lipschitz-stetig mit Konstanten $L_G$ bzw.\ $L_\theta$ (im linearen Spezialfall gelten $G(a) - G(P_K a) = G(\eye - P_K)a$ sowie entsprechend f\"ur $G_\theta$), so folgt durch Dreiecksungleichung $\normt{G(a) - G_\theta(P_{N,K} a)}{L^2} \le L_G\normt{(\eye - P_K)a}{L^2} + \normt{(G - G_\theta)(P_K a)}{L^2} + L_\theta\normt{(P_K - P_{N,K})a}{L^2}$. In einer orthonormalen Basis liefert der Satz von Parseval f\"ur den Eingangs-Abbruchterm exakt
\begin{equation}
  \normt{(\eye - P_K)v}{L^2}^2 = \sum_{\abs{k} > K} \abs{\hat{v}_k}^2.
  \label{eq:III_8_parseval}
\end{equation}
\end{satzbox}
```

