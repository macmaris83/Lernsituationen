"""Install the BFS 2.0 presentation on the existing SCORM and editor entry points."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'tools/bfs_bac'))
from build import declare, locations

STYLES = ('styles','phases','review-layout','progress','situation','material-views','footer-version','print','teacher-view','materials')

def apply_presentation_assets(folder):
    new = {}
    manifest = ET.parse(folder/'imsmanifest.xml')
    pages = [folder/p for p in {n.get('href') for n in manifest.findall('.//{*}file')}
             if p.endswith('.html') and ((p.startswith('material/') or '/' not in p) and p not in ('scorm.html','druckansicht.html','feedback.html','ls-glossar.html','peer-check.html'))]
    for file in sorted(pages):
        source = file.read_text()
        if 'assets/form20-styles.css' in source:
            if 'form20-check.js' not in source:
                file.write_text(re.sub(r'(<script defer src="([^"]*)form20\.js">)',r'<script defer src="\2form20-check.js"></script>\1',source))
            if file.parent.name == 'material' and 'form20-materials.css' not in source:
                source = file.read_text().replace('</head>','<link rel="stylesheet" href="../assets/form20-materials.css"></head>',1)
                file.write_text(source)
            continue
        if '</head>' not in source.lower(): continue
        prefix = '../' * (len(file.relative_to(folder).parts)-1)+'assets/'
        search = re.compile(r'<link\b[^>]*href="([^"]*)"[^>]*>',re.I)
        # Keep subject-specific document, editor and accessibility styles. The reference
        # supplies the common styles with its own order, including phase layout.
        source = search.sub(lambda m:'' if m[1].split('/')[-1].split('?')[0] in {f'{n}.css' for n in STYLES} else m[0],source)
        names = ('styles','phases','review-layout','progress','situation','material-views','lesson','footer-version','teacher-view')
        if file.parent.name == 'material': names += ('materials',)
        style = ''.join(f'<link rel="stylesheet" href="{prefix}form20-{name}.css">' for name in names)
        style += f'<link rel="stylesheet" href="{prefix}form20-print.css" media="print">'
        style += f'<link rel="stylesheet" href="{prefix}form20-terms.css"><link rel="stylesheet" href="{prefix}form20-adapter.css"><script defer src="{prefix}form20.js"></script>'
        style = style.replace('<script defer', f'<script defer src="{prefix}form20-check.js"></script><script defer',1)
        source = re.sub(r'</head>',lambda _:style+'</head>',source,count=1,flags=re.I)
        file.write_text(source)
    for css in (HERE/'reference').glob('*.css'):
        new['assets/form20-'+css.name]=css.read_bytes()
    new['assets/form20-check.js']=(HERE/'reference'/'check.js').read_bytes()
    new['assets/form20.js']=(HERE/'form.js').read_bytes()
    new['assets/form20-adapter.css']=(HERE/'adapter.css').read_bytes()
    # Inline and imported reference sheets resolve the original school images in assets.
    for name,data in new.items():
        dest=folder/name
        if not dest.exists() or dest.read_bytes()!=data: dest.write_bytes(data)
    xp = folder/'assets/bfs-checks-xp.js'
    original = xp.read_text()
    marker = '    ui.render({points:Math.round(points*100)/100,maxPoints:100});'
    if marker in original and 'window.BFS_CURRENT_GRADE' not in original:
        xp.write_text(original.replace(marker,'    window.BFS_CURRENT_GRADE = {points:Math.round(points*100)/100,maxPoints:100};\n    ui.render(window.BFS_CURRENT_GRADE);',1))
    declare(folder,[*new, *(['Paketversion.json'] if (folder/'Paketversion.json').exists() else [])])
    print(folder.relative_to(ROOT) if folder.is_relative_to(ROOT) else folder, len(pages), flush=True)


def apply(folder):
    import chrome
    import appearance
    import finish_view
    import path_guidance
    import illustrations
    import learner_view
    import material_menu
    import task_focus
    import terms_content
    import positive_answers
    import terms_position

    apply_presentation_assets(folder)
    illustrations.apply(folder)
    material_menu.apply(folder)
    chrome.apply(folder)
    declare(folder, task_focus.apply(folder))
    terms_position.apply(folder)
    learner_view.apply(folder)
    declare(folder, appearance.apply(folder))
    terms_content.apply(folder, illustrations.key(folder))
    positive_answers.apply(folder, illustrations.key(folder)=='BUERO')
    declare(folder, finish_view.apply(folder, illustrations.key(folder)=='BUERO'))
    path_guidance.apply(folder, office_package=illustrations.key(folder)=='BUERO')


if __name__=='__main__':
    for folder in locations():
        apply(folder)
