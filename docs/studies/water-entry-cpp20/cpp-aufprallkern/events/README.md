# C++20-Ereignisbeobachter
CPU-Postprozessor und synthetische Regressionen; kein Phasentransport,
keine Grenzflächenrekonstruktion, kein CFD- oder Eintauchsolver.

`event_observer.hpp` stellt zwei Header-only-Funktionen bereit: `observe`
liest `std::span`-Ansichten der z,y,x-Felder und disjunkter, binärer
Messmasken (oben, kugelnah/unten, Vent); `infer` wertet die zeitgeordnete
Zeile von Zuständen aus. Solver müssen vorab signierten Kugelabstand
in Metern, Zeit in Sekunden, Schaumbereich/Masken und Zelllänge in Metern
liefern. Gas wird über alpha Wasser < alpha Grenzwert und ausschließlich
über flächenbenachbarte Zellen gemessen. Kein periodischer Rand-Wrap.
Ein gemeinsames Komponentenlabel und horizontale Schnittflächen sind
Konnektivitätsdiagnosen, nicht Messungen einer exakten Halsform.
Verliert ein Kandidat die beobachtete Verbindung erst nach Kontakt,
wird das Zeitintervall und die Persistenz separat festgehalten.
Fehlgeschlagene Auflösung ist kein Beleg für Verschluss. Ein Übergang
zu unaufgelösten Abtastungen vergrößert ggf. die Ereignisklammer.
 
Die zwei Kandidaten sind **oben ↔ Vent** und **oben ↔ unten**. Ein tiefer
Schnitt kann die zweite Verbindung aufheben, ohne die erste zu ändern.
Die physische Klassifikation als Oberflächenverschluss oder
Tiefenabschnürung braucht zusätzlich Ortsnachweis, echte Solverfelder
und Netz-, Ausgabezeit- und Alpha-Sensitivität.
 
Reproduktion (nur C++20-Standardbibliothek):
 
    g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Wconversion -Werror test_event_observer.cpp -o check_events
    ./check_events
    g++ -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer test_event_observer.cpp -o check_events_sanitized
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./check_events_sanitized

LeakSanitizer ist hier wegen ptrace nicht lauffähig; nur seine Prüfung ist
deaktiviert. ASan und UBSan bleiben aktiv.
