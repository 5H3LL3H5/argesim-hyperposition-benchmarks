## M55 – Anfangszustand am belegten Kontakt

Für einen belassenen Modellstart am Kontakt liegt der Schwerpunkt
bei +D/2 über dem ungestörten Flüssigkeitsspiegel; z zeigt nach oben,
die Anfangsgeschwindigkeit ist -U₀. Drall bleibt gemäß Fallprofil null.
Abwurfhöhe und Freigabezustand werden nicht aus dieser Randbedingung
zurückgerechnet.

Der optionale kurze Vorlauf ist ausdrücklich eine künstliche
Ballistik-Prüfung mit konstanter Schwerkraft, ohne Luftwiderstand.
Er wird vom bekannten Endzustand aus für ein willkürlich gewähltes
kurzes Zeitfenster konstruiert. Die Vorwärtsintegration stoppt genau
an der ersten Berührung und gibt den unbenutzten Schrittanteil an den
Fluid-/Körperschritt zurück. Keinesfalls mit der ballistischen Gleichung
unterhalb des Flüssigkeitsspiegels weiterlaufen.
