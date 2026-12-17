## M61 – Teilnachweis für den Cloud-Runner, kein Aufprall-Go

Dot Cloud, Linux x86_64, GCC 14.2.0. Neun logische CPUs sichtbar
(CPU-Affinität 0–8), MemTotal ~9,73 GiB und beim Versuch ~8,39 GiB
MemAvailable, im Arbeitsvolume etwa 61,25 GB frei. Diese Momentaufnahme
ist weder eine Speicherreservierung noch eine Zusage zu neun CPU-Kernen.
Kein zusätzlicher Rechner, kostenpflichtiger Runner oder Hosted-CI-Lauf.

Gebundener Einzelkern-Pilot: genau eine MAC-Druckprojektion pro
anisotroper Dichteverteilung (Wasser-/Luft-Dichtesprung), ohne
Produktions-Aufprall. Die Quellgitter sind isotrope periodische Würfel.
Bei 24³/32³/48³/64³ wurden die Prüfzeiten und kumulierten Maximal-RSS
ausgegeben. Der größte Versuch nutzt rund 65 MiB RSS und 2,37 s
für die Druckprojektion. Keine Hochrechnung als Messwert ausgeben:
Mehrgitter, freie Oberfläche, Viskosität, Teilzellen, Frame-Ausgaben
und Neustartdateien verändern das Budget erheblich. CMake-CLI fehlt,
für die C++20-Kontrolle genügte der vorhandene GCC.

Freigabe für beide Fall-Läufe weiterhin offen: erst Endgitter,
Schrittweiten-/Zeitlimit, vollständigen Backend-Check und
Checkpoints eines gekoppelten Kurzfalls festlegen; dann Peak-RSS,
Datenträgerbedarf und Zeitbedarf an genau dieser Pipeline messen.
Dieses Protokoll qualifiziert nur den Runner für kleine isolierte Tests,
nicht M61 insgesamt und nicht die teuren Vollfälle.
