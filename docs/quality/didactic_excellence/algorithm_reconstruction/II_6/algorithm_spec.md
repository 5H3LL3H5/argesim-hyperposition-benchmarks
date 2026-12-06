# Blind Algorithm Specification: II_6
Source Chapter: book/canonical/band2/ch16_des_devs_kopplung.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Deterministischer \texttt{HyperTime}-DEVS-Scheduler]
\label{alg:II_6_devs_scheduler}
\textbf{Eingabe:} Anfangszeit $t_{\mathrm{init}} \in \mathcal{T}_{\mathrm{HT}}$, Min-Heap $H = \emptyset$, Sequenzz\"ahler $s \leftarrow 0$, Horizont $t_{\mathrm{end}} \in \mathbb{Q}_{\ge 0}$, Limit $N_{\max}$.\\
\textbf{Ausgabe:} Kausal geordnete Ereignisspur und verarbeitete Ereignisanzahl $n_{\mathrm{proc}}$.
\begin{enumerate}
  \item \textbf{Planung (\texttt{schedule\_at(t, prio, fn)}):}
    Pr\"ufe $t \ge t_{\mathrm{akt}}$ (sonst Fehler \enquote{Vergangenheit}); erzeuge $e = (t, \mathrm{prio}, s, \mathrm{fn}, \mathrm{cancelled}=\mathrm{false})$, schiebe $e$ in $H$, $s \leftarrow s + 1$.
  \item \textbf{Absage (\texttt{cancel(e)}):} Setze $e.\mathrm{cancelled} \leftarrow \mathrm{true}$ (idempotent in $\bigO(1)$).
  \item \textbf{Hauptschleife (\texttt{run(t\_end)}):} $n_{\mathrm{proc}} \leftarrow 0$. Solange $H \neq \emptyset$:
  \begin{enumerate}
    \item Verwerfe stornierte Eintr\"age am Kopf von $H$ (\texttt{while H[0].cancelled: heappop(H)}).
    \item Falls $H = \emptyset$ oder $H[0].t.\mathrm{macro} > t_{\mathrm{end}}$: Schleife beenden.
    \item Falls $n_{\mathrm{proc}} \ge N_{\max}$: Abbruch (\texttt{max\_events}).
    \item Entnehme $e \leftarrow \mathrm{heappop}(H)$, setze $t_{\mathrm{akt}} \leftarrow e.t$, f\"uhre $e.\mathrm{fn}()$ aus (kann neue Ereignisse f\"ur $t' \ge t_{\mathrm{akt}}$ planen), $n_{\mathrm{proc}} \leftarrow n_{\mathrm{proc}} + 1$.
    \item \emph{Gekoppelte Parallel-DEVS-Koordinatorschleife (Phase 1 \& 2):} Sollen gleichzeitige Ausgaben kausal gekoppelt werden, entnimmt der Koordinator zu $t_{\mathrm{akt}} = H[0].t$ zuerst \emph{alle} f\"alligen internen Komponenten $I_{\min}$ (gleiches $t_{\mathrm{akt}}$):
      \begin{itemize}
        \item \emph{Phase 1 (Ausgaben \& Routing):} Werte f\"ur jedes $d \in I_{\min}$ die Ausgabefunktion $y_d^b \leftarrow \lambda_d(s_d)$ auf dem gemeinsamen Vorzustand aus; leite Ausgaben entlang $\mathrm{EOC}$ nach au{\ss}en und entlang $\mathrm{IC}$ in komponentenweise Eingangs-Bags $x_j^b \leftarrow x_j^b \uplus \mathrm{IC}_{d\to j}(y_d^b)$ (sowie externe Eing\"ange via $\mathrm{EIC}$).
        \item \emph{Phase 2 (\"Uberg\"ange \& Neuplanung):} F\"ur jede betroffene Komponente $j \in I_{\min} \cup \{k : x_k^b \neq \emptyset\}$ aktualisiere den Zustand per $\tint$ ($j \in I_{\min}, x_j^b = \emptyset$), $\tcon$ ($j \in I_{\min}, x_j^b \neq \emptyset$) oder $\textfn$ ($j \notin I_{\min}, x_j^b \neq \emptyset$) mit $e_j \leftarrow t_{\mathrm{akt}} - t_{\mathrm{last},j}$, sage deren alten Heap-Eintrag per \texttt{cancel} ab und plane den neuen Termin $t_{\mathrm{akt}} + \ta_j(s_j')$ (bzw.\ $t_{\mathrm{akt}}.\mathrm{after\_epsilon}(1)$ bei $\ta_j = 0$).
      \end{itemize}
  \end{enumerate}
  \item Falls $t_{\mathrm{akt}}.\mathrm{macro} < t_{\mathrm{end}}$: setze $t_{\mathrm{akt}} \leftarrow (t_{\mathrm{end}}, 0)$.
\end{enumerate}
\end{algorithmus}
```

