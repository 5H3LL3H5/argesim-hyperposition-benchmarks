# Blind Algorithm Specification: II_9
Source Chapter: book/canonical/band2/ch19_ereigniskalender_scheduler.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Intrusives In-Place-\texttt{reschedule} im $d$-\"aren Heap]
\label{alg:II_9_dary}
\textbf{Eingabe:} Heap-Array $\mathrm{heap}[0..N-1]$ von Handles, Positionsfeld $\mathrm{pos}[\cdot]$, Knotenhandle $h$, neue Zeit $t_{\mathrm{neu}}$, neue Priorit\"at $p_{\mathrm{neu}}$.
\begin{enumerate}
  \item \textbf{Validierung:} Pr\"ufe $\mathrm{pos}[h] \neq \bot$; falls ung\"ultig, wirf Fehler.
  \item \textbf{Schl\"ussel-Update:} Setze $\mathrm{node}[h].\mathrm{time} \leftarrow t_{\mathrm{neu}}$, $\mathrm{node}[h].\mathrm{prio} \leftarrow p_{\mathrm{neu}}$, $\mathrm{node}[h].\mathrm{seq} \leftarrow \mathrm{next\_seq}()$.
  \item \textbf{Aufstieg (\texttt{sift\_up}):} Lese $i \leftarrow \mathrm{pos}[h]$. Solange $i > 0$ und $\mathrm{key}(i) < \mathrm{key}(\lfloor(i-1)/d\rfloor)$, tausche mit Elternknoten, aktualisiere $\mathrm{pos}$ beider Handles und setze $i \leftarrow \lfloor(i-1)/d\rfloor$.
  \item \textbf{Abstieg (\texttt{sift\_down}):} Lese $i \leftarrow \mathrm{pos}[h]$. Solange erstes Kind $c_0 = d\cdot i + 1 < N$, bestimme kleinstes Kind $c_* = \arg\min_{c_0 \le c < \min(N, c_0+d)} \mathrm{key}(c)$. Falls $\mathrm{key}(c_*) < \mathrm{key}(i)$, tausche $i \leftrightarrow c_*$, aktualisiere $\mathrm{pos}$ und setze $i \leftarrow c_*$; sonst brich ab.
\end{enumerate}
\end{algorithmus}
```

## Algorithm Block 2
```latex
\begin{algorithmus}[Breitensch\"atzung und Re-Sizing in \texttt{CalendarQueue}]
\label{alg:II_9_calendar_resize}
\textbf{Eingabe:} Aktive Eintr\"age $\mathcal{A}$ mit $\abs{\mathcal{A}} = N$, neue Bucketzahl $\nbuckets' \in [\nbuckets_{\min}, \nbuckets_{\max}]$ (nach $N > 2\nbuckets \Rightarrow 2\nbuckets$, $N < \nbuckets/2 \Rightarrow \nbuckets/2$ oder Tombstone-Kompaktifizierung).
\begin{enumerate}
  \item \textbf{Stichprobe:} Extrahiere die $m = \min(N, 25)$ kleinsten Makrozeiten $t_{(0)} \le \dots \le t_{(m-1)}$ aus $\mathcal{A}$.
  \item \textbf{Ausrei{\ss}er-Filter:} Bilde positive Abst\"ande $\mathcal{D} = \{d_k = t_{(k+1)} - t_{(k)} > 0\}$. Falls $\mathcal{D} \neq \emptyset$, berechne $\bar{d} = \mathrm{mean}(\mathcal{D})$ und setze die neue Fachbreite $\calwidth' = \mathrm{mean}\{d \in \mathcal{D} : d \le 3\bar{d}\}$ (sonst $\calwidth' \leftarrow \bar{d}$ bzw.\ $1{,}0$).
  \item \textbf{Re-Hashing:} Allokiere $\nbuckets'$ leere Bucket-Heaps, f\"uge jeden aktiven Eintrag $e \in \mathcal{A}$ in Bucket $\lfloor t_e / \calwidth' \rfloor \bmod \nbuckets'$ ein und setze $\calepoch_{\mathrm{cur}} \leftarrow \min_{e \in \mathcal{A}} \lfloor t_e / \calwidth' \rfloor$.
\end{enumerate}
\end{algorithmus}
```

## Algorithm Block 3
```latex
\begin{algorithmus}[Sprossenerzeugung und Promotion in \texttt{LadderQueue}]
\label{alg:II_9_ladder_rung}
\textbf{Eingabe:} \texttt{Top}-Liste, Sprossen-Stapel $\mathrm{Rungs}$, \texttt{Bottom}-Min-Heap, Schwelle $\mathrm{threshold}$, Max-Sprossen $R_{\max}$.
\begin{enumerate}
  \item \textbf{\texttt{push(e)}:} Liegt $t_e \ge \mathrm{top\_start}$, h\"ange $e$ in $O(1)$ an \texttt{Top} an. Sonst suche die erste Sprosse $r$ mit $t_e \ge r.\mathrm{start}$ und Bucket-Index $b \ge r.\mathrm{cur}$ und schiebe $e$ dort ein; liegt $t_e$ vor allen Sprossen, f\"uge in \texttt{Bottom} ein (und spalte \texttt{Bottom} bei Gr\"o{\ss}e $\ge 2\,\mathrm{threshold}$ in eine neue Untersprosse bzw.\ nach \texttt{Top}).
  \item \textbf{\texttt{\_refill\_bottom()} bei leerem \texttt{Bottom}:} Solange \texttt{Rungs} nicht leer ist, nimm den n\"achsten nichtleeren Bucket $B$ der obersten Sprosse (und verwerfe Tombstones):
  \begin{enumerate}
    \item Ist $\abs{B} \le \mathrm{threshold}$ oder $\abs{\mathrm{Rungs}} \ge R_{\max}$, wende \texttt{heapify(B)} an und setze $\texttt{Bottom} \leftarrow B$.
    \item Sonst bilde eine neue Untersprosse mit $[\mathrm{lo}, \mathrm{hi}] = [\min B, \max B]$, $\nbuckets = \max(4, \min(\nbuckets_{\max}, \abs{B}))$ und $\calwidth = (\mathrm{hi} - \mathrm{lo})/(\nbuckets - 1)$, verteile $B$ darauf und iteriere.
  \end{enumerate}
  \item \textbf{Promotion aus \texttt{Top}:} Ist \texttt{Rungs} ersch\"opft, \"uberf\"uhre alle lebenden Eintr\"age aus \texttt{Top} bei $\abs{\mathrm{Top}} \le \mathrm{threshold}$ direkt in \texttt{Bottom}, sonst erzeuge daraus die erste Sprosse und setze $\mathrm{top\_start} \leftarrow \mathrm{lo} + \nbuckets\cdot\calwidth$.
\end{enumerate}
\end{algorithmus}
```

