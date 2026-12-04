"""Install the BFS task focus without altering authored work or SCORM state."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PAGES = ("index", "handlungssituation", "begriffstraining", "informieren", "planen",
         "entscheiden", "durchfuehren", "bewerten", "reflektieren")
ASSETS = ["assets/bac-focus.css", "assets/bac-focus.js"]


def apply(folder):
    folder = Path(folder)
    manifest = folder / "imsmanifest.xml"
    if (folder / "informieren.html").is_file():
        pages = [folder / (name + ".html") for name in PAGES if (folder / (name + ".html")).exists()]
        schema = "phase"
    else:
        index = folder / "index.html"
        if (folder / "app.js").exists() and 'id="page"' in index.read_text():
            schema = "office"
        elif (folder / "engine.js").exists() and 'id="app"' in index.read_text():
            schema = "exercise"
        else:
            raise ValueError(f"Unknown BFS presentation in {folder}")
        pages = [index]
    for name in ASSETS:
        destination = folder / name
        destination.parent.mkdir(exist_ok=True)
        content = (HERE / Path(name).name.removeprefix("bac-")).read_bytes()
        if not destination.is_file() or destination.read_bytes() != content:
            destination.write_bytes(content)
    includes = f'<link rel="stylesheet" href="{ASSETS[0]}"><script defer src="{ASSETS[1]}" data-bac-schema="{schema}"></script>'
    for page in pages:
        source = page.read_text()
        if ASSETS[1] not in source:
            if source.count("</head>") != 1:
                raise ValueError(f"No unique head in {page}")
            page.write_text(source.replace("</head>", includes + "</head>"))
    data = manifest.read_text()
    for name in ASSETS:
        if re.search(r'<file\b[^>]*\bhref=["\']' + re.escape(name) + '["\']', data):
            continue
        if data.count("</resource>") != 1:
            raise ValueError(f"No unique launch resource in {manifest}")
        data = data.replace("</resource>", f'<file href="{name}" />\n    </resource>')
    if data != manifest.read_text():
        manifest.write_text(data)
    return schema
