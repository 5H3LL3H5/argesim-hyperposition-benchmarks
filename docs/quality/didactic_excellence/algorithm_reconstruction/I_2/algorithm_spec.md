# Blind Algorithm Specification: I_2
Source Chapter: book/canonical/band1/ch02_phaenomene_zu_modellen.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Systematische Modellbildung aus Bilanzen]
\label{alg:I_2_modellierung}
\textbf{Eingabe:} Physikalisches System und Zielgr\"o{\ss}en.\\
\textbf{Ausgabe:} Konsistente Modellgleichung (\texttt{rhs} oder \texttt{res}), Anfangsbedingungen und Einheitenvertrag.
\begin{enumerate}
  \item \textbf{Systemgrenze und Kontrollvolumen festlegen:} Innenraum und Umgebung sauber trennen; positive Koordinaten- und Z\"ahlpfeilrichtungen eindeutig zeichnen.
  \item \textbf{Bilanzgr\"o{\ss}en identifizieren:} Alle Speichergr\"o{\ss}en (Masse, Impuls, Ladung, Stoffmenge, Energie) benennen und \glref{eq:I_2_allg_bilanz} anschreiben.
  \item \textbf{Konstitutive Gesetze einsetzen:} Fl\"usse und Kr\"afte durch Zustandsgr\"o{\ss}en ausdr\"ucken; Vorzeichen anhand r\"ucktreibender oder dissipativer Wirkung pr\"ufen.
  \item \textbf{Gleichungsstruktur pr\"ufen:} Lassen sich alle algebraischen Bindungen eindeutig aufl\"osen? Falls ja: explizite ODE $\tdot{\statevec{y}} = \statevec{f}(t,\statevec{y})$; falls nein: DAE-Residualform $\statevec{F}(t,\statevec{y},\tdot{\statevec{y}}) = \zero$ beibehalten.
  \item \textbf{Anfangs- und Randbedingungen bestimmen:} Bei DAEs algebraische Konsistenz am Start und nach Schaltvorg\"angen (\glref{eq:I_2_rc_stromsprung}) erzwingen.
  \item \textbf{Dimensions- und Vorzeichenprobe:} Jeden Term auf identische SI-Einheit pr\"ufen und ein Gleichgewicht ($\tdot{\statevec{y}} = \zero$) durch Einsetzen verifizieren.
\end{enumerate}
\end{algorithmus}
```

