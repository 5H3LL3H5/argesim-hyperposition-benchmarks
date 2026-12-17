# Cornell-Export: Bildindex geprüft, Laborzeit offen
Die zwei exportierten Dateien haben im Prüfbereich dieselbe dekodierte
Bildfolge und Wiedergabezeit. Numerisch validiert wurden die vier
entsprechenden Panel-Ausschnitte **zwischen beiden Encodings** mit
Lag-Suche. Das überprüft Exportparität, nicht den Trigger-Versatz
zwischen den Originalkameras. Keine Pixel/Originaldateien in diesem Ordner.

Reproduktion (Python, NumPy, FFmpeg und ffprobe; externes Audit, kein
Teil des C++20-Simulationskerns):
 
    python -B audit_playback.py /path/Truscott_Aristoff_GFM2008.mpg /path/Truscott_Aristoff_GFM2008.m2v

Die Analyse verwendet best-effort-dekodierte PTS; relative Wiedergabezeit
beginnt bei null am ersten Bild. Die begrenzte Sichtprüfung des tiefen
Halses in der hydrophoben Seitenansicht ergibt das Intervall n1175–1176,
aber keinen physikalischen Abschnürzeitpunkt. Keine bitgleichen
aufeinanderfolgenden normierten Panelbilder im Prüfbereich, doch
Kompressionsartefakte schließen Wiederholung ursprünglicher Bilder nicht aus.

Primärquellen: Die Begleitnotiz arXiv:0810.1888 bezeichnet Drauf- und
Seitenansichten des ersten Blocks als synchronisiert, nennt jedoch
andere Parameter als die Titelkarte. Phys. Fluids 21, 121703 (2009),
DOI:10.1063/1.3272264 beschreibt synchronisierte Top-/Seitenkameras bei
800 fps sowie 97,5 ms Abstand der in Abb. 1 gedruckten Einzelbilder.
Keine Quelle verifiziert, welche Rohbildindizes den einzelnen Cornell-
Wiedergabebildern entsprechen. Freigabe physikalischer Zeiten: HOLD.
