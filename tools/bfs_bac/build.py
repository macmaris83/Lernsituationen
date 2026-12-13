"""Install the BRC LS03 interaction model into the existing BFS dual SCORM masters."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread
from urllib.parse import quote
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import focus
import materials
import organisation
import situation

ROOT = Path(__file__).resolve().parents[2]
BFS = ROOT/'Fachbereiche/BFSdual'
OFFICE = BFS/'LF06/Buero/LS09'


def locations():
    return sorted(p.parent for p in BFS.rglob('imsmanifest.xml') if p.parent.name.startswith('LS'))


def declare(folder, names):
    manifest = folder/'imsmanifest.xml'
    markup = manifest.read_text()
    known = {f.get('href') for f in ET.fromstring(markup).findall('.//{*}file')}
    added = []
    for name in sorted(set(names) - known):
        if not (folder/name).is_file(): raise FileNotFoundError(folder/name)
        added.append(f'      <file href="{name}" />\n')
    if added:
        if markup.count('</resource>') != 1: raise ValueError(manifest)
        manifest.write_text(markup.replace('</resource>', ''.join(added)+'    </resource>'))


def install(folder):
    import paths
    import case_rows
    import glossary
    organisation.apply(folder)
    situation.apply(folder)
    additions = materials.apply(folder)
    focus.apply(folder)
    paths.apply(folder)
    case_rows.apply(folder)
    glossary.apply(folder)
    declare(folder, additions)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass


def build_pdfs(folders, documents_only=False):
    import printouts
    from playwright.sync_api import sync_playwright
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    def one(folder):
        url=f'http://127.0.0.1:{server.server_port}/'+quote(folder.relative_to(ROOT).as_posix())
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
            try: printouts.build(folder,browser,url,documents_only)
            finally: browser.close()
        declare(folder, [f.relative_to(folder).as_posix() for f in (folder/'pdf').glob('*.pdf')])
        print('PDF',folder.relative_to(BFS),flush=True)
    try:
        failures=[]
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs={pool.submit(one,folder): folder for folder in folders}
            for job in as_completed(jobs):
                try: job.result()
                except Exception as exc:
                    failures.append((jobs[job],exc))
                    print(f'PDF-Fehler {jobs[job].relative_to(BFS)}: {exc}',flush=True)
        if failures:
            raise RuntimeError(', '.join(str(f.relative_to(BFS)) for f,_ in failures)) from failures[0][1]
    finally:
        server.shutdown()
        server.server_close()


def office_archive():
    filename=OFFICE.parent/'LS_6_9_Buero_mit_Zukunft_Erklaerbilder_SCORM12.zip'
    with ZipFile(filename.with_suffix('.tmp'),'w',ZIP_DEFLATED,compresslevel=6) as archive:
        manifest = ET.parse(OFFICE/'imsmanifest.xml')
        files={'imsmanifest.xml'}|{x.get('href') for x in manifest.findall('.//{*}file')}
        for name in sorted(files):
            archive.write(OFFICE/name,name)
    filename.with_suffix('.tmp').replace(filename)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=['install','pdf','print-documents','office-zip'])
    parser.add_argument('cases',nargs='*',help='Relative Pfade, z. B. LF02/LS01')
    args=parser.parse_args()
    cases=[BFS/p for p in args.cases] if args.cases else locations()
    if args.step in ('pdf','print-documents'): build_pdfs(cases, documents_only=args.step=='print-documents')
    elif args.step=='office-zip': office_archive()
    else:
        for case in cases: install(case)
