"""Install the BFS-dual orientation graphics and the AIS translator."""
from html import escape
from pathlib import Path
import re
import shutil
from xml.etree import ElementTree

from illustrations import SourceTree, key, read_office_page, rewrite
from organisation import radar
from learner_view import remove_weights, strip_case_times

HERE = Path(__file__).parent
WEIGHTS = {
    'LF01-LS01': (6,4,4,6,5), 'LF01-LS02': (6,4,5,6,4), 'LF01-LS03': (6,4,5,6,5),
    'LF02-LS01': (6,5,5,5,5), 'LF02-LS02': (6,5,6,5,4), 'LF02-LS03': (6,4,4,6,5),
    'LF02-LS04': (6,5,5,6,6), 'LF02-LS05': (6,5,4,6,5), 'LF02-LS06A': (6,5,4,6,6),
    'LF02-LS06B': (6,5,4,6,6), 'LF02-LS07': (6,5,5,5,6),
    'LF03-LS01': (6,4,4,6,5), 'LF03-LS02': (6,4,4,6,6), 'LF03-LS03': (6,5,5,6,5),
    'LF06-LS01': (6,3,3,4,3), 'LF06-LS02': (6,3,4,4,3), 'LF06-LS03': (6,3,3,4,4),
    'LF06-LS04': (6,3,3,4,4), 'LF06-LS05': (6,3,4,4,4), 'LF06-LS06': (6,3,3,4,5),
    'LF06-LS07': (6,4,4,5,3), 'LF06-LS08': (6,4,3,5,3), 'BUERO': (6,4,3,5,4),
}
ICON = 'translator-icon.webp'
SHARED_PHOTO = 'assets/global-bike-standort.jpg'
OFFICE_PHOTO = 'assets/global-bike-besprechung.png'
PHOTO_LABEL = 'Global Bike · Standort mit Fahrrädern vor dem Eingang.'


def illustration(folder, pack):
    root = HERE.parents[1] / 'Fachbereiche/BFSdual'
    if pack == 'BUERO':
        source = root / 'LF01/LS03/assets/LS_1_3_Jan_Richter_Emma_Fuchs_und_Lina_Peters_klaeren_Zustaendigkeiten.png'
        file, label = OFFICE_PHOTO, 'Besprechung an einem Büroarbeitsplatz bei Global Bike.'
    elif pack == 'LF01-LS02':
        file = 'material/Materialmedien/M1/LF01_LS01_2_M1_B01_Hoehenverstellbarer_Montagearbeitsplatz.png'
        return file, 'Ein höhenverstellbarer Montagearbeitsplatz bei Global Bike.'
    elif pack.startswith('LF06-'):
        return None
    else:
        source = root / 'LF06/LS01/assets/cover.jpg'
        file, label = SHARED_PHOTO, PHOTO_LABEL
    target = folder / file
    if not target.exists() or target.read_bytes() != source.read_bytes():
        shutil.copyfile(source, target)
    return file, label


def replace_picture(markup, replacement):
    if replacement is None:
        return markup
    url, caption = map(escape, replacement)
    edits = []
    for node in SourceTree(markup).root.descendants():
        if node.tag != 'figure' or not node.attrs.get('data-image-slot','').startswith('orientation'):
            continue
        for img in (item for item in node.descendants() if item.tag == 'img'):
            tag = re.sub(r'\bsrc="[^"]*"',f'src="{url}"',markup[img.start:img.inner])
            tag = re.sub(r'\balt="[^"]*"',f'alt="{caption}"',tag)
            edits.append((img.start,img.inner,tag))
        for link in (item for item in node.children if item.tag == 'a'):
            edits.append((link.start,link.inner,re.sub(r'\bhref="[^"]*"',f'href="{url}"',markup[link.start:link.inner])))
        for label in (item for item in node.children if item.tag == 'figcaption'):
            edits.append((label.inner,markup.rfind('</figcaption>',label.inner,label.end),caption))
    return rewrite(markup,edits)


def orientation(markup, pack, photo):
    markup = re.sub(r'<figure class="weight-radar orientation-competence-chart"[^>]*>.*?</figure>',
                    lambda _: radar(WEIGHTS[pack]), markup, flags=re.S)
    markup = remove_weights(markup)
    return replace_picture(markup, photo)


def without_duration(markup):
    return re.sub(r'\s*·\s*\d+(?:\s*–\s*\d+)?\s*(?:Unterrichtsstunden|UStd\.|Minuten)', '', strip_case_times(markup))


def update_print(folder):
    print_path = folder / 'druckansicht.html'
    raw = print_path.read_text()
    pack = key(folder)
    updated = orientation(raw, pack, illustration(folder,pack))
    marker = re.search(r'<h[12][^>]*>\s*Handlungssituation', updated)
    if marker:
        updated = without_duration(updated[:marker.start()]) + updated[marker.start():]
    if updated != raw:
        print_path.write_text(updated)


def apply(folder):
    import json
    pack = key(folder)
    photo = illustration(folder,pack)
    path = folder / ('data.js' if pack == 'BUERO' else 'index.html')
    raw = path.read_text()
    if pack == 'BUERO':
        source,start,end = read_office_page(raw,'index')
        path.write_text(raw[:start]+json.dumps(without_duration(orientation(source,pack,photo)),ensure_ascii=False)+raw[end:])
    else:
        path.write_text(without_duration(orientation(raw,pack,photo)))
    manifest = ElementTree.parse(folder/'imsmanifest.xml')
    files = [node.get('href') for node in manifest.findall('.//{*}resource/{*}file')]
    assets = [f'assets/{asset}' for asset in ('translator.css','translator.js',ICON)]
    if photo and photo[0] in (SHARED_PHOTO,OFFICE_PHOTO):
        assets.append(photo[0])
    for asset in assets[:3]:
        shutil.copyfile(HERE / Path(asset).name, folder/asset)
    for name in files:
        if not name.endswith('.html') or name in ('scorm.html','druckansicht.html','lehrkraft.html'):
            continue
        page = folder / name
        content = page.read_text()
        if 'assets/translator.js' in content:
            continue
        prefix = '../' * (len(Path(name).parts)-1)
        add = f'<link rel="stylesheet" href="{prefix}{assets[0]}"><script src="{prefix}{assets[1]}" defer></script>'
        page.write_text(re.sub(r'</head\s*>',add+'</head>',content,count=1,flags=re.I))
    return assets
