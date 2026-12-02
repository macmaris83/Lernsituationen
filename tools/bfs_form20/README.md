# BFS dual · Form und Bedienung 2.0

`python tools/bfs_form20/install.py` übernimmt die gemeinsame Präsentation in die vorhandenen BFS-dual-Master. Das Skript setzt Textkarten, Materialmenüs, Phasennavigation und Aufgabenfokus auf. Es bindet den Fachbegriffscheck zuletzt ein, damit der Übergang Informieren → Fachbegriffscheck → Planen erhalten bleibt. Die Minuten stammen aus den jeweiligen Aufgaben. Der Timer startet beim Öffnen, der Gong ist zuschaltbar.

`python tools/bfs_form20/print_view.py` übernimmt die Abbildungen und die Reihenfolge in die Druckansichten und erzeugt die Gesamtdokumente neu. Die Originalbelege und die Phasen-PDFs sind eigenständige Dateien. Übungen stehen bei ihren Arbeitsaufträgen, redaktionelle Quellen im Lehrkraftbereich.

Für die Webansicht verwendet der Fachbegriffscheck die vorhandenen Antwortoptionen, Erklärungen und Glossarziele. Die abgegebenen Antworten laufen über den bestehenden SCORM-Speicher. Den detaillierten Kartenstapel mit Reihenfolge, Sicherheitseinschätzung und Wiederholungen hält die aktuelle Browsersitzung.

Zum Export der katalogisierten Fälle dient `python tools/master.py export --id …`. Das eigenständige Büropaket bewahrt sein Startdokument und seine Manifestkennung.
