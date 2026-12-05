# Mathematical Prerequisites: I_1

## Prerequisite Block 1
```latex
\begin{definitionbox}[Verifikation und Validierung]
\label{def:I_1_verif_valid}
\begin{itemize}
  \item \textbf{Verifikation (\enquote{L\"osen wir die Gleichungen richtig?}):} Pr\"ufung, ob ein numerisches Verfahren und seine Softwareimplementierung das vorgegebene mathematische Modell innerhalb vereinbarter Fehlerschranken korrekt l\"osen. Typische Werkzeuge sind analytische Modellreferenzen (wie \glref{eq:I_1_elliptisch} oder \glref{eq:I_1_temp_exakt}), Konvergenzordnungsproben, Energie- und Erhaltungsbilanzen sowie Vergleiche mit unabh\"angigen Referenzl\"osern.
  \item \textbf{Validierung (\enquote{L\"osen wir die richtigen Gleichungen?}):} Pr\"ufung, inwieweit das mathematische Modell die reale physikalische Wirklichkeit --- gemessen durch unabh\"angige Experimente oder Felddaten --- f\"ur den vorgesehenen Einsatzzweck hinreichend genau abbildet.
\end{itemize}
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{definitionbox}[Grundlegende Problemklassen der dynamischen Simulation]
\label{def:I_1_klassen}
Sei $t \in [\tzero, \tend]$ die Zeit und $\statevec{y}(t) \in \R^d$ der Zustandsvektor. Man unterscheidet:
\begin{enumerate}
  \item \textbf{Gew\"ohnliche Differentialgleichung (ODE):} $\tdot{\statevec{y}}(t) = \statevec{f}(t, \statevec{y}(t))$ mit $\statevec{y}(\tzero) = \statevec{y}_0$. Der Zustand bestimmt die momentane \"Anderungsrate explizit (Band~I, \kapref{ch:I_5}--\kapref{ch:I_7}).
  \item \textbf{Differential-algebraische Gleichung (DAE):} $\statevec{F}(t, \statevec{y}(t), \tdot{\statevec{y}}(t)) = \zero$ mit singul\"arer Ableitungsmatrix $\partial\statevec{F}/\partial\tdot{\statevec{y}}$. Zeitliche Evolution ist an algebraische Zwangsbedingungen (wie eine feste Pendell\"ange oder Kirchhoffsche Maschens\"atze) gekoppelt (\kapref{ch:I_8}).
  \item \textbf{Partielle Differentialgleichung (PDE):} Das Feld $u(t, \statevec{x})$ h\"angt zus\"atzlich von Ortskoordinaten $\statevec{x} \in \Omega \subset \R^m$ ab, und die Gleichung verkn\"upft zeitliche mit r\"aumlichen Ableitungen wie $u_t = \alpha u_{xx}$ (\kapref{ch:I_10}).
  \item \textbf{Ereignisdiskrete Systeme (DES):} Zustands\"anderungen treten nicht kontinuierlich, sondern nur an abz\"ahlbar vielen diskreten Ereigniszeitpunkten auf, etwa in Warteschlangen oder quantisierten Zustandsverfahren (\volref[Kapitel~II.6--II.9]{II}{ch:II_6}).
  \item \textbf{Hybride dynamische Systeme:} Kontinuierliche ODE/DAE-Phasen wechseln an ereignisgesteuerten Schaltschwellen $g(t,\statevec{y})=0$ die Gleichung oder erfahren Spr\"unge im Zustand, etwa bei St\"o{\ss}en oder Schaltern (\kapref{ch:I_9}).
\end{enumerate}
\end{definitionbox}
```

