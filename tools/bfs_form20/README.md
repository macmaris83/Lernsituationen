# BFS dual · Form und Bedienung 2.0

`python tools/bfs_form20/install.py` übernimmt die gemeinsame Präsentation in die vorhandenen BFS-dual-Master. Die gemeinsamen Styles und der Kartenablauf liegen in `reference/`. Die Anpassung in `form.js` bindet vorhandene Aufgaben, Fachbegriffe, Glossarlinks, Editor und SCORM-Speicherung an. Originale Aufgaben und Dokumente bleiben die Quelle.

Für die Webansicht verwendet der Fachbegriffscheck die vorhandenen Antwortoptionen, Erklärungen und Glossarziele. Die abgegebenen Antworten laufen über den bestehenden SCORM-Speicher. Den detaillierten Kartenstapel mit Reihenfolge, Sicherheitseinschätzung und Wiederholungen hält die aktuelle Browsersitzung.

Zum Export der katalogisierten Fälle dient `python tools/master.py export --id …`. Das eigenständige Büropaket bewahrt sein Startdokument und seine Manifestkennung.
