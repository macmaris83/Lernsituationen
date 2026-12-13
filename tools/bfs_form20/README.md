# BFS dual · Form und Bedienung 2.0

`python tools/bfs_form20/install.py` übernimmt die gemeinsame Präsentation in die vorhandenen BFS-dual-Master. Der Materialzugriff ist anfangs eingeklappt. Direkt unter dem Fall stehen die Prüffragen als eigene Akkordeons ohne Timer. Die Uhr startet ab Informieren beim Öffnen des Auftrags. In BFS dual markiert die Wahl von A, B oder C den Auswahlauftrag direkt als erledigt.

`python tools/bfs_form20/print_view.py` übernimmt die Abbildungen und die Reihenfolge in die Druckansichten und erzeugt die Gesamtdokumente neu. Die Originalbelege und die Phasen-PDFs sind eigenständige Dateien. Übungen stehen bei ihren Arbeitsaufträgen, redaktionelle Quellen im Lehrkraftbereich.

Für die Webansicht verwendet der Fachbegriffscheck die vorhandenen Antwortoptionen, Erklärungen und Glossarziele. Die abgegebenen Antworten laufen über den bestehenden SCORM-Speicher. Den detaillierten Kartenstapel mit Reihenfolge, Sicherheitseinschätzung und Wiederholungen hält die aktuelle Browsersitzung.

Zum Export der katalogisierten Fälle dient `python tools/master.py export --id …`. Das eigenständige Büropaket bewahrt sein Startdokument und seine Manifestkennung.
