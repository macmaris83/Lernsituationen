import base64, html, json, re, sys
from pathlib import Path
import fitz
PHASES = ('informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren')

def plain(markup):
 return html.unescape(re.sub(r'<[^>]+>', '', markup))

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'tools/fixtures/history-pdf-update.json').read_text())
CATALOG=[p for p in json.loads((ROOT/'master-katalog.json').read_text())['packages'] if p['id'] in DATA]
FONTROOT=Path('/usr/share/fonts/truetype/dejavu')
FONT_FILES={b:FONTROOT/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf') for b in (True,False)}
FONTS={b:fitz.Font(fontfile=str(f)) for b,f in FONT_FILES.items()}
def compact(t):
 return ''.join(c.lower() for c in t if c.isalnum())

def page_text(page):
 chars=[]
 for block in page.get_text('rawdict')['blocks']:
  for line in block.get('lines',[]):
   for span in line['spans']:
    chars.extend((char,span) for char in span['chars'] if char['c'].isalnum())
 return ''.join(char['c'].lower() for char,_ in chars),chars

def line_matches(doc, old, extracted):
 needle=compact(old)
 for page in doc:
  text,chars=extracted[page.number]
  for m in re.finditer(re.escape(needle),text):
   seq=chars[m.start():m.end()]
   lines={}
   for ch,span in seq:
    lines.setdefault(ch['origin'][1],[]).append((ch,span))
   yield page.number, list(lines.values()), page

def replace_pdf(source,changes,old_version,new_version,write):
 doc=fitz.open(source)
 jobs={}
 extracted=[page_text(page) for page in doc]
 for old,new in changes:
  matches=list(line_matches(doc,old,extracted))
  if len(matches)!=1:
   current=list(line_matches(doc,plain(new),extracted))
   if not matches and len(current)==1:
    continue
   raise ValueError(f'{source}: {len(matches)} matches for {old!r}')
  page_number, lines, page=matches[0]
  first,span=lines[0][0]
  x,y=first['origin']
  size=span['size']
  rgb=span['color']
  color=(rgb>>16,(rgb>>8)&255,rgb&255)
  color=tuple(c/255 for c in color)
  for line in lines:
   bbox=fitz.Rect(line[0][0]['bbox'])
   for ch,_ in line[1:]:
    bbox|=fitz.Rect(ch['bbox'])
   # Include punctuation immediately after the final word while avoiding neighboring labels.
   bbox.x1+=size*.44
   mid=(bbox.y0+bbox.y1)/2
   page.add_redact_annot(fitz.Rect(bbox.x0,mid-1,bbox.x1,mid+1),fill=False,cross_out=False)
  baselines=[line[0][0]['origin'][1] for line in lines]
  leading=min([b-a for a,b in zip(baselines,baselines[1:])],default=size*1.45)
  right=page.rect.width-(42 if x<80 else 47)
  words=plain(new).split()
  operator=plain(re.search(r'<strong>(.*?)</strong>',new).group(1))
  assert len(operator.split())==1
  placements=[]
  pos=x
  first_token=True
  for word in words:
   bold=first_token
   font=FONTS[bold]
   width=font.text_length(word,fontsize=size)
   if pos+width>right:
    y+=leading
    pos=x
   placements.append((pos,y,word,bold,color,size))
   pos+=width+FONTS[False].text_length(' ',fontsize=size)
   first_token=False
  if y>baselines[-1]+.1:
   raise ValueError(f'{source} page {page.number+1}: replacement needs more lines {old!r} -> {new!r}')
  jobs.setdefault(page_number,[]).extend(placements)
 for page in doc:
  # Version digits form a separate, fixed-width run in the footer.
  for b in page.get_text('dict')['blocks']:
   for l in b.get('lines',[]):
    for s in l['spans']:
     if not re.search(r'(?:Paketversion|Version) '+re.escape(old_version)+r'\b',s['text']):
      continue
     text=s['text'].replace(old_version,new_version)
     x,y=s['origin']; size=s['size']; rgb=s['color']
     color=tuple(c/255 for c in (rgb>>16,(rgb>>8)&255,rgb&255))
     bold='Bold' in s['font']
     rect=fitz.Rect(s['bbox']); mid=(rect.y0+rect.y1)/2
     page.add_redact_annot(fitz.Rect(rect.x0,mid-1,rect.x1+.1,mid+1),fill=False,cross_out=False)
     jobs.setdefault(page.number,[]).append((x,y,text,bold,color,size))
 if not jobs or not write: return
 for page_number, placements in jobs.items():
  page=doc[page_number]
  page.apply_redactions(images=0,graphics=0,text=0)
  for x,y,text,bold,color,size in placements:
   page.insert_text((x,y),text,fontname='HistoryBold' if bold else 'HistoryRegular',
                    fontfile=str(FONT_FILES[bold]),fontsize=size,color=color)
 doc.subset_fonts()
 output=source.with_suffix('.tmp.pdf')
 doc.save(output,garbage=4,deflate=True)
 with fitz.open(output) as updated:
  assert len(updated)==len(doc)
  text=''.join(compact(p.get_text()) for p in updated)
  for old,new in changes:
   assert compact(plain(new)) in text,(source,new)
   assert compact(old) not in text,(source,old)
 output.replace(source)

def main():
 write='--write' in sys.argv
 files=0
 teacher={}
 for package in CATALOG:
  id=package['id']; folder=ROOT/package['master']; bindings=DATA[id]
  old_version='1.8.5' if id=='GESCHICHTE-IDN' else '1.8.3'
  new_version='1.8.16' if id=='GESCHICHTE-IDN' else '1.8.15'
  for phase,replacements in bindings.items():
   source=folder/'pdf'/f'GoodNotes_Phase_{phase}_W1.pdf'
   replace_pdf(source,replacements,old_version,new_version,write)
   if write:
    embedded=folder/f'goodnotes-phase-{phase}-W1.js'
    old=embedded.read_text()
    new,n=re.subn(r'(?<==")[A-Za-z0-9+/=]+(?=";)',base64.b64encode(source.read_bytes()).decode(),old)
    assert n==1,embedded
    if old!=new: embedded.write_text(new)
    assert base64.b64decode(re.search(r'="([A-Za-z0-9+/=]+)";',new).group(1))==source.read_bytes()
   files+=1
  changes=[change for phase in PHASES for change in bindings[phase]]
  replace_pdf(next((folder/'pdf').glob('Gesamtdruck*.pdf')),changes,old_version,new_version,write)
  files+=1
  if id=='GESCHICHTE-IDN':
   teacher[folder.parent/'Lehrkraft/Identitaet_und_Nation_Lehrkraft.pdf']=(changes,old_version,new_version)
  elif id.endswith('Presse'):
   teacher[folder.parent/'Presse/Presse_Rollenauftrag_1914.pdf']=(changes,old_version,new_version)
  else:
   for name in ('Spielleitung_1914','Loesungen_und_Erwartungshorizont_1914'):
    teacher[folder.parent/f'Lehrkraft/{name}.pdf']=(changes,old_version,new_version)
 for f,args in teacher.items():
  replace_pdf(f,*args,write)
  files+=1
 print(f'{files} PDF-Dateien: Aufgaben gefunden'+(' und aktualisiert' if write else ''))
if __name__=='__main__': main()
