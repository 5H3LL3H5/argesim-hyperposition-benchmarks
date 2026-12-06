# Blind Algorithm Specification: III_7
Source Chapter: book/canonical/band3/ch29_sciml_grundlagen_c18.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Leckagefreie Systemidentifikation und Rollout-Pr\"ufung]
\label{alg:III_7_ident}
\textbf{Eingabe:} Zeitreihen $\{(u_n, y_n)\}_{n=0}^{N-1}$ oder getrennte Versuchsreihen; Embargo-L\"ange $E \ge \max(n_a, n_b)$; Modellfamilie.\\
\textbf{Ausgabe:} Identifizierte Parameter $\paramvec$, getrennte Ein-Schritt- und Freilauf-Metriken, Kostenbilanz.
\begin{enumerate}
  \item \textbf{Strikte Aufteilung:} Teile Zeitreihen chronologisch mit Sicherheitsabstand $E$ (\texttt{ChronologicalGroupSplit}) oder trenne nach unabh\"angigen Messl\"aufen (Muskel~1 vs.\ Muskel~2 bei C18). Bestimme Normierungsgr\"o{\ss}en $(\mu, \sigma)$ \emph{ausschlie{\ss}lich} auf den Trainingsdaten.
  \item \textbf{Klassische Referenz zuerst:} Passe ein lineares ARX-Modell mittels spaltenskalierter Householder-QR-Zerlegung an und werte den freien geschlossenen Rollout~\eqref{eq:III_7_c18_arx} auf dem Testdatensatz aus.
  \item \textbf{Lernendes Modell und Residualform:} Trainiere ein statisches Residual-MLP auf $(y_n - \hat{y}_n^{\mathrm{ARX}})$, ein rekurrentes Netz mittels BPTT bzw.\ ein kausales FNO auf Fenstern der Vergangenheit.
  \item \textbf{Ehrliche Rollout-Bewertung:} Protokolliere Ein-Schritt-Metriken (\emph{Teacher Forcing}) und geschlossenen Freilauf (\emph{Free Run}) getrennt; dokumentiere Datenherkunft und Pr\"ufsummen.
\end{enumerate}
\end{algorithmus}
```

