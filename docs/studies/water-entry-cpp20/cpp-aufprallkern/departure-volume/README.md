# Geometrie-Nachweis für Abfahrtsvolumina

M5 prüft aus Ecktrajektorien erzeugte, orientierte konvexe Polyeder. Die Prüfroutine fordert pro Kante genau zwei gegenläufige Inzidenzen, planare konvexe Flächen und nach außen zeigende Normalen. Das Volumen folgt aus orientierten Tetraedern um einen inneren Referenzpunkt; der Maßstab wird für die numerische Prüfung normiert.

Für achsenparallele Abfahrtsquader wird der Übertrag auf dem logischen Einheitsgitter in acht oder mehr disjunkte Zellteile zerlegt. Jeder Teil behält ungerollten Zellindex und kanonischen periodischen Eigentümer. Die Prüfung kontrolliert Lage, Volumenabdeckung und Überlappung auch nach periodischer Identifikation. Testfall: aus M4 rückverfolgte Zielzelle mit gemischten Vorzeichen über die periodische Naht; acht Teile einschließlich Kanten und Ecken, beide Nahtvorzeichen; gezielte Ausfälle für offene oder umgedrehte Flächen, fehlende und doppelte Teile. Der optimierte Lauf und der ASan-/UBSan-Lauf liefern identische Ausgaben.

Die Polyederprüfung ist nicht auf Quader beschränkt. Der implementierte Gitter-Zerleger ist dagegen ausdrücklich **achsenparallel**; nichtplanare oder nichtkonvexe Fußabdrücke und gekrümmte Scherflächen werden nicht verallgemeinert. Keine PLIC-Wasserverteilung oder simulierten Aufprallfelder. Koordinaten und Volumina dieser Tests sind dimensionslos.

```sh
g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O2 test_m5.cpp -o /tmp/wm5
/tmp/wm5
```
