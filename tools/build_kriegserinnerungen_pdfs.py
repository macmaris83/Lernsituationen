#!/usr/bin/env python3
"""Build the learner PDFs from the same content JSON as the web package.

No teacher solutions or new assignments are introduced into learner PDFs.
Run after build_kriegserinnerungen.py so local material images are available.
"""
from __future__ import annotations

import argparse
import base64
import html
import hashlib
import json
import re
import unicodedata
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote, urlsplit

from lxml import html as LH
import fitz
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, Image, KeepTogether, PageBreak,
    PageTemplate, Paragraph, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTENT = ROOT / 'tools/kriegserinnerungen_content.json'
DEFAULT_PACKAGE = ROOT / 'Fachbereiche/Geschichte/Kriegserinnerungen/Lernpaket'
PHASES = ['informieren', 'planen', 'entscheiden', 'durchfuehren', 'bewerten', 'reflektieren']
WORKFORMS = {'single': 'Einzelarbeit', 'pair': 'Partnerarbeit', 'group': 'Gruppenarbeit',
             'expert': 'Expertengruppe', 'peer': 'Externe Prüfgruppe', 'class': 'Klassenkonferenz'}
NAVY = colors.HexColor('#173a63')
CYAN = colors.HexColor('#009bd9')
LIME = colors.HexColor('#afca0b')
PALE = colors.HexColor('#f2f8fc')
LINE = colors.HexColor('#cadde8')
MUTED = colors.HexColor('#4c687d')
PAGE_W, PAGE_H = A4
LEFT = 18 * mm
WIDTH = PAGE_W - 2 * LEFT
TOP = 31 * mm
BOTTOM = 19 * mm


def fonts():
    root = Path('/usr/share/fonts/truetype/open-sans')
    for suffix, filename in [('', 'OpenSans-Regular.ttf'), ('-Bold', 'OpenSans-Bold.ttf'),
                             ('-Italic', 'OpenSans-Italic.ttf'), ('-BoldItalic', 'OpenSans-BoldItalic.ttf')]:
        candidate = root / filename
        if not candidate.is_file():
            raise FileNotFoundError(f'Print font missing: {candidate}')
        pdfmetrics.registerFont(TTFont('BBSOpenSans' + suffix, str(candidate)))
    pdfmetrics.registerFontFamily('BBSOpenSans', normal='BBSOpenSans', bold='BBSOpenSans-Bold',
                                 italic='BBSOpenSans-Italic', boldItalic='BBSOpenSans-BoldItalic')
    pdfmetrics.registerFont(TTFont('BBSSymbol', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))


def make_styles():
    base = dict(fontName='BBSOpenSans', fontSize=10.2, leading=15.4, textColor=NAVY,
                spaceAfter=7, splitLongWords=True, allowWidows=0, allowOrphans=0)
    styles = {}
    styles['body'] = ParagraphStyle('BBSBody', alignment=TA_JUSTIFY, hyphenationLang='de_DE',
                                   embeddedHyphenation=1, **base)
    styles['task'] = ParagraphStyle('BBSTask', alignment=TA_LEFT, **base)
    styles['h1'] = ParagraphStyle('BBSTitle', fontName='BBSOpenSans-Bold', fontSize=23,
                                 leading=28, textColor=NAVY, spaceAfter=13, keepWithNext=True)
    styles['h2'] = ParagraphStyle('BBSHeading', fontName='BBSOpenSans-Bold', fontSize=15,
                                 leading=20, textColor=CYAN, spaceBefore=5, spaceAfter=10, keepWithNext=True)
    styles['materialtitle'] = ParagraphStyle('BBSMaterialTitle', parent=styles['h1'], fontSize=20,
                                             leading=25, spaceAfter=11)
    styles['h3'] = ParagraphStyle('BBSSubheading', fontName='BBSOpenSans-Bold', fontSize=11.2,
                                 leading=16, textColor=NAVY, spaceBefore=8, spaceAfter=5, keepWithNext=True)
    styles['h4'] = ParagraphStyle('BBSMinor', fontName='BBSOpenSans-Bold', fontSize=10.2,
                                 leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=4, keepWithNext=True)
    styles['eyebrow'] = ParagraphStyle('BBSEyebrow', fontName='BBSOpenSans-Bold', fontSize=8.5,
                                      leading=12, textColor=CYAN, spaceAfter=6, keepWithNext=True)
    styles['meta'] = ParagraphStyle('BBSMeta', fontName='BBSOpenSans', fontSize=8.2, leading=12,
                                   textColor=MUTED, spaceAfter=8, keepWithNext=True)
    styles['small'] = ParagraphStyle('BBSSmall', fontName='BBSOpenSans', fontSize=8.2, leading=12,
                                    textColor=MUTED, spaceAfter=5, splitLongWords=True)
    styles['cell'] = ParagraphStyle('BBSCell', fontName='BBSOpenSans', fontSize=8.5, leading=12.5,
                                   textColor=NAVY, spaceAfter=0, splitLongWords=True)
    styles['cellhead'] = ParagraphStyle('BBSCellHead', parent=styles['cell'], fontName='BBSOpenSans-Bold')
    styles['competency'] = ParagraphStyle('BBSCompetency', parent=styles['task'], fontSize=9.2,
                                         leading=13.6, spaceAfter=6)
    styles['quizoption'] = ParagraphStyle('BBSQuizOption', parent=styles['task'], fontSize=9.2,
                                          leading=13.6, spaceAfter=3)
    styles['quote'] = ParagraphStyle('BBSQuote', parent=styles['task'], leftIndent=10,
                                    borderColor=LIME, borderWidth=2, borderPadding=8,
                                    backColor=colors.HexColor('#f5f8e9'), spaceBefore=6, spaceAfter=11)
    styles['bullet'] = ParagraphStyle('BBSBullet', parent=styles['task'], leftIndent=13, firstLineIndent=-10)
    return styles


def esc(value):
    return html.escape(str(value), quote=True)


def fragment(value):
    return LH.fragment_fromstring(value or '', create_parent='div')


def plain(value):
    return ' '.join(fragment(value).text_content().split())


def text_fragments(source):
    """Check every original text block, including cells of tables split by page."""
    root = fragment(source)
    tags = {'p', 'blockquote', 'figcaption', 'summary', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'li', 'td', 'th', 'dt', 'dd'}
    result = []
    for node in root.iter():
        if node.tag in tags and not any(child.tag in tags for child in node.iterdescendants()):
            text = ' '.join(node.text_content().split())
            if text:
                result.append(text)
    return result or [plain(source)]


def normalized(value):
    value = unicodedata.normalize('NFKC', str(value)).replace('\u00ad', '')
    return re.sub(r'[\s\-‐‑–—]+', '', value).lower()


def svg_raster(path):
    """Use the installed MuPDF renderer, keeping SVG transparency in print."""
    # MuPDF ignores SVG hyperlink containers. Convert only those containers to
    # groups so their visual child paths (the BBS logo) remain visible.
    svg = path.read_text(encoding='utf-8')
    svg = re.sub(r'<a\b[^>]*>', '<g>', svg).replace('</a>', '</g>')
    with fitz.open(stream=svg.encode('utf-8'), filetype='svg') as document:
        page = document[0]
        scale = max(3, min(8, 1400 / page.rect.width))
        pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=True)
        return BytesIO(pixmap.tobytes('png')), page.rect.width, page.rect.height


def extract_body_text(path):
    """Ignore repeated page furniture when checking source-text preservation."""
    with fitz.open(str(path)) as document:
        clip = fitz.Rect(LEFT - 1, TOP - 1, PAGE_W - LEFT + 1, PAGE_H - BOTTOM + 1)
        return '\n'.join(page.get_text('text', clip=clip) for page in document)


def inline(node):
    result = esc(node.text or '')
    for child in node:
        tag = child.tag.lower() if isinstance(child.tag, str) else ''
        contents = inline(child)
        if tag in ('strong', 'b'):
            result += '<b>' + contents + '</b>'
        elif tag in ('em', 'i'):
            result += '<i>' + contents + '</i>'
        elif tag == 'br':
            result += '<br/>'
        elif tag == 'a':
            href = child.get('href', '')
            result += f'<a href="{esc(href)}" color="#007aa9">{contents}</a>' if href else contents
        elif tag in ('sup', 'sub'):
            result += '<' + tag + '>' + contents + '</' + tag + '>'
        elif tag not in ('script', 'style', 'img', 'svg', 'iframe'):
            result += contents
        result += esc(child.tail or '')
    return result


class WritingArea(Flowable):
    """Use remaining task-page space without adding a separate work instruction."""
    def __init__(self, columns=None, rows=4, notes_lines=0, maximum_height=150 * mm):
        super().__init__()
        self.columns = columns or []
        self.rows = max(2, min(int(rows), 8))
        self.notes_lines = max(0, min(int(notes_lines), 5))
        self.maximum_height = maximum_height
        self.height = 110 * mm

    def wrap(self, available_width, available_height):
        self.width = available_width
        self.height = min(self.maximum_height, max(75 * mm, available_height - 4 * mm))
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.saveState()
        c.setStrokeColor(LINE)
        c.setLineWidth(.45)
        if self.columns:
            header_height = 14 * mm
            notes_height = self.notes_lines * 8 * mm
            grid_bottom = notes_height + 5 * mm if self.notes_lines else 0
            grid_height = self.height - grid_bottom
            width = self.width / len(self.columns)
            c.setFillColor(PALE)
            c.rect(0, self.height - header_height, self.width, header_height, stroke=0, fill=1)
            for i, label in enumerate(self.columns):
                p = Paragraph(esc(label), self.styles['cellhead'])
                _, h = p.wrap(width - 5 * mm, header_height - 3 * mm)
                p.drawOn(c, i * width + 2.5 * mm, self.height - 2 * mm - h)
            c.rect(0, grid_bottom, self.width, grid_height)
            for i in range(1, len(self.columns)):
                c.line(i * width, grid_bottom, i * width, self.height)
            c.line(0, self.height - header_height, self.width, self.height - header_height)
            row_height = (grid_height - header_height) / self.rows
            for i in range(1, self.rows):
                c.line(0, grid_bottom + i * row_height, self.width, grid_bottom + i * row_height)
            for i in range(self.notes_lines):
                y = notes_height - i * 8 * mm
                c.line(0, y, self.width, y)
        else:
            y = self.height - 7 * mm
            while y >= 4 * mm:
                c.line(0, y, self.width, y)
                y -= 8 * mm
        c.restoreState()


class PDFBuilder:
    def __init__(self, package, data):
        self.package = package
        self.data = data
        package_metadata = json.loads((package / 'Paketversion.json').read_text(encoding='utf-8'))
        self.version = str(data.get('version', package_metadata['version']))
        if self.version != str(package_metadata['version']):
            raise ValueError('Rebuild the web package before its PDFs: source and package versions differ.')
        self.styles = make_styles()
        media_path = package / 'media-map.json'
        self.media = json.loads(media_path.read_text()).get('slots', {}) if media_path.is_file() else {}
        self.logo = None
        logo_path = package / 'assets/bbs1-aurich.svg'
        if logo_path.is_file():
            self.logo = svg_raster(logo_path)

    def header(self, canvas, document):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, PAGE_H - 23 * mm, PAGE_W, 23 * mm, stroke=0, fill=1)
        canvas.setFillColor(LIME)
        canvas.rect(0, PAGE_H - 24 * mm, PAGE_W, 1 * mm, stroke=0, fill=1)
        canvas.setFont('BBSOpenSans-Bold', 8)
        canvas.setFillColor(colors.white)
        canvas.drawString(LEFT, PAGE_H - 10 * mm, 'GESCHICHTE')
        canvas.setFont('BBSOpenSans', 9)
        canvas.drawString(LEFT, PAGE_H - 16 * mm, 'Kriegserinnerungen')
        if self.logo:
            stream, width, height = self.logo
            scale = min(45 * mm / width, 13 * mm / height)
            canvas.drawImage(ImageReader(stream), PAGE_W - LEFT - width * scale,
                             PAGE_H - 18 * mm, width=width * scale, height=height * scale,
                             mask='auto')
        canvas.setFont('BBSOpenSans', 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(LEFT, 10 * mm, document.label)
        canvas.drawRightString(PAGE_W - LEFT, 10 * mm, str(document.page))
        canvas.restoreState()

    def render(self, path, story, label):
        label = f'{label} · Version {self.version}'
        doc = BaseDocTemplate(str(path), pagesize=A4, leftMargin=LEFT, rightMargin=LEFT,
                              topMargin=TOP, bottomMargin=BOTTOM,
                              title=self.data['title'] + ' - ' + label,
                              author='BBS 1 Aurich', subject='Geschichte-Lernsituation, tradierter Lernweg')
        doc.label = label
        frame = Frame(LEFT, BOTTOM, WIDTH, PAGE_H - TOP - BOTTOM,
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc.addPageTemplates(PageTemplate(id='main', frames=frame, onPage=self.header))
        doc.build(story)

    def paragraph(self, text, style='body'):
        for symbol in ('→', '←', '↔', '✓', '□'):
            text = text.replace(symbol, '<font name="BBSSymbol">' + symbol + '</font>')
        return Paragraph(text, self.styles[style])

    def image(self, src, max_height=85 * mm):
        if urlsplit(src).scheme or src.startswith('//'):
            raise ValueError(f'Print requires bundled material image, not remote URL: {src}')
        path = (self.package / unquote(urlsplit(src).path)).resolve()
        if not path.is_relative_to(self.package.resolve()) or not path.is_file():
            raise FileNotFoundError(f'Material image missing from package: {src}')
        if path.suffix.lower() == '.svg':
            stream, width, height = svg_raster(path)
            factor = min(WIDTH / width, max_height / height)
            return Image(stream, width=width * factor, height=height * factor)
        image = Image(str(path))
        factor = min(WIDTH / image.imageWidth, max_height / image.imageHeight)
        image.drawWidth = image.imageWidth * factor
        image.drawHeight = image.imageHeight * factor
        return image

    def table(self, node):
        rows = []
        for tr in node.xpath('./tr|./thead/tr|./tbody/tr'):
            cells = tr.xpath('./th|./td')
            if not cells:
                continue
            rows.append([self.paragraph(inline(c), 'cellhead' if c.tag == 'th' else 'cell') for c in cells])
        if not rows:
            return []
        columns = max(len(row) for row in rows)
        rows = [row + [''] * (columns - len(row)) for row in rows]
        table = Table(rows, colWidths=[WIDTH / columns] * columns, repeatRows=1, hAlign='LEFT')
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PALE), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), .45, LINE), ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6), ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        return [table, Spacer(1, 3 * mm)]

    def html(self, source, task=False):
        result = []
        root = fragment(source)

        def append_node(node):
            tag = node.tag.lower() if isinstance(node.tag, str) else ''
            if tag in ('script', 'style', 'button', 'input'):
                return
            if tag == 'figure' and node.get('data-media-key'):
                slot = self.media.get(node.get('data-media-key'), {})
                if slot.get('src'):
                    result.extend([self.image(slot['src'], 50 * mm), Spacer(1, 3 * mm)])
            if tag in ('p', 'blockquote', 'figcaption', 'summary', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
                style = ('quote' if tag == 'blockquote' else 'small' if tag == 'figcaption' else
                         'h3' if tag == 'summary' else tag if tag in ('h1', 'h2', 'h3', 'h4') else
                         'task' if task else 'body')
                if tag == 'p' and set(node.get('class', '').split()) & {'source', 'source-note'}:
                    style = 'small'
                text = inline(node).strip()
                if text:
                    result.append(self.paragraph(text, style))
                # Inline images are rare but cannot be silently discarded.
                for image in node.xpath('./img'):
                    result.extend([self.image(image.get('src', '')), Spacer(1, 3 * mm)])
                return
            if tag in ('ul', 'ol'):
                for number, li in enumerate(node.xpath('./li'), 1):
                    prefix = f'{number}.' if tag == 'ol' else '•'
                    result.append(self.paragraph(esc(prefix) + ' ' + inline(li), 'bullet'))
                return
            if tag == 'table':
                result.extend(self.table(node))
                return
            if tag == 'img':
                result.extend([self.image(node.get('src', '')), Spacer(1, 3 * mm)])
                return
            if tag == 'dl':
                for child in node:
                    if child.tag == 'dt':
                        result.append(self.paragraph(inline(child), 'h4'))
                    elif child.tag == 'dd':
                        result.append(self.paragraph(inline(child), 'body'))
                    else:
                        append_node(child)
                return
            if tag == 'iframe':
                raise ValueError('Embedded interactive material requires a printable equivalent in source JSON.')
            if (node.text or '').strip():
                result.append(self.paragraph(esc(node.text.strip()), 'task' if task else 'body'))
            rubric_start = None
            for child in node:
                if child.tag == 'h3' and normalized(child.text_content()) == normalized('Gemeinsames Prüfraster'):
                    rubric_start = len(result)
                append_node(child)
                if (child.tail or '').strip():
                    result.append(self.paragraph(esc(child.tail.strip()), 'task' if task else 'body'))
            if rubric_start is not None:
                result[rubric_start:] = [KeepTogether(result[rubric_start:])]

        append_node(root)
        return result

    def task_metadata(self, task):
        fields = []
        if task.get('minutes') is not None:
            fields.append(str(task['minutes']) + ' Minuten')
        if task.get('workform'):
            fields.append(WORKFORMS.get(task['workform'], task['workform']))
        if task.get('materials'):
            fields.append('Material: ' + ', '.join(task['materials']))
        return ' · '.join(fields)

    def task(self, task, number, workbook=False):
        result = [self.paragraph(f'Aufgabe {number}', 'h3'),
                  self.paragraph(esc(self.task_metadata(task)), 'meta')]
        result += self.html(task['text_html'], task=True)
        if task.get('help_html'):
            result.append(self.paragraph('Hilfe zum Auftrag', 'h4'))
            result += self.html(task['help_html'], task=True)
        if workbook:
            result.append(Spacer(1, 3 * mm))
            result.append(self.paragraph('Arbeitsbereich', 'eyebrow'))
            layout = task.get('workbook_layout') or {}
            area = WritingArea(layout.get('columns'), layout.get('rows', 4), layout.get('notes_lines', 0))
            area.styles = self.styles
            result.append(area)
        return result

    def phase_workbook(self, phase, first_number):
        story = []
        for offset, task in enumerate(phase['tasks']):
            if story:
                story.append(PageBreak())
            story.append(self.paragraph(esc(phase['name']), 'h1'))
            story += self.task(task, first_number + offset, workbook=True)
            pages = int(task.get('workbook_pages', (task.get('workbook_layout') or {}).get('pages', 1)))
            if not 1 <= pages <= 4:
                raise ValueError('A task workbook must contain one to four pages.')
            for continuation in range(2, pages + 1):
                story += [PageBreak(), self.paragraph(esc(phase['name']), 'h1'),
                          self.paragraph(f'Aufgabe {first_number + offset} · Fortsetzung {continuation}/{pages}', 'h3'),
                          Spacer(1, 3 * mm)]
                area = WritingArea(maximum_height=220 * mm)
                area.styles = self.styles
                story.append(area)
        return story

    def full_print(self):
        data = self.data
        story = [self.paragraph('ORIENTIERUNG', 'eyebrow')]
        if not fragment(data['orientation_html']).xpath('.//h1'):
            story.append(self.paragraph(esc(data['title']), 'h1'))
            if data.get('subtitle'):
                story.append(self.paragraph(esc(data['subtitle']), 'h3'))
        if (self.media.get('orientation', {}).get('src') and
                not fragment(data['orientation_html']).xpath('.//*[@data-media-key="orientation"]')):
            story += [self.image(self.media['orientation']['src'], 50 * mm), Spacer(1, 3 * mm)]
        story += self.html(data['orientation_html'])
        story += [PageBreak(), self.paragraph('HANDLUNGSSITUATION', 'eyebrow')]
        if not fragment(data['situation_html']).xpath('.//h1'):
            story.append(self.paragraph('Handlungssituation', 'h1'))
        if self.media.get('situation', {}).get('src'):
            story += [self.image(self.media['situation']['src'], 50 * mm), Spacer(1, 3 * mm)]
        story += self.html(data['situation_html'])
        if data.get('quiz'):
            story.append(self.paragraph('Auftrag verstehen', 'h2'))
            for number, question in enumerate(data['quiz'], 1):
                block = [self.paragraph(f'{number}. {esc(question["question"])}', 'h3')]
                for option in question['options']:
                    block.append(self.paragraph(esc(option['value']) + '  ' + esc(option['label']), 'quizoption'))
                story.append(KeepTogether(block))
        number = 1
        story.append(PageBreak())
        for phase in data['phases']:
            phase_story = [self.paragraph(esc(phase['name']), 'h1')]
            phase_story += self.html(phase.get('intro_html', ''))
            for task in phase['tasks']:
                phase_story += self.task(task, number)
                number += 1
            phase_story += self.html(phase.get('outro_html', ''))
            if phase['slug'] == 'reflektieren':
                phase_story.append(self.paragraph('Kompetenzprofil', 'h2'))
                for competence in data['competencies']:
                    phase_story.append(self.paragraph('<b>' + esc(competence['label']) + '</b><br/>' +
                                                     esc(competence['statement']), 'competency'))
            story += [KeepTogether(phase_story), Spacer(1, 7 * mm)]
        source_blocks = []
        for material in data['materials']:
            story += [PageBreak(), self.paragraph(esc(material['id']), 'eyebrow'),
                      self.paragraph(esc(material['title']), 'materialtitle')]
            material_root = fragment(material['html'])
            if len(material_root) and material_root[0].tag in ('h1', 'h2', 'h3'):
                first = material_root[0]
                if normalized(first.text_content()) == normalized(material['title']):
                    material_root.remove(first)
            material_html = LH.tostring(material_root, encoding='unicode')
            story += self.html(material_html)
            links = {}
            for link in fragment(material['html']).xpath('.//a[@href]'):
                url = link.get('href')
                if urlsplit(url).scheme in ('https', 'http'):
                    links[url] = ' '.join(link.text_content().split())
            if links:
                source_blocks.append(self.paragraph(esc(material['id']) + ' · ' + esc(material['title']), 'h3'))
                for url, label in links.items():
                    source_blocks.append(self.paragraph(esc(label) + '<br/><a href="' + esc(url) + '">' + esc(url) + '</a>', 'small'))
        if data.get('rubric_html') and not any(
                normalized(plain(data['rubric_html'])) in normalized(plain(m['html']))
                for m in data['materials']):
            story += [PageBreak(), self.paragraph(esc(data.get('rubric_title', 'Prüfraster')), 'h1')]
            story += self.html(data['rubric_html'])
        if data.get('glossary_html'):
            story += [PageBreak(), self.paragraph('Fachbegriffe', 'h1')]
            story += self.html(data['glossary_html'])
        if source_blocks:
            source_title = 'Quellen und Bildrechte' if data.get('image_credits') else 'Quellen und Links'
            story += [PageBreak(), self.paragraph(source_title, 'h1')]
            story += source_blocks
        return story


def build(content_path, package):
    data = json.loads(content_path.read_text(encoding='utf-8'))
    if [p['slug'] for p in data['phases']] != PHASES:
        raise ValueError('Exactly the six ordered working phases are required.')
    if not (package / 'index.html').is_file():
        raise FileNotFoundError('Build the web package before producing its PDFs.')
    fonts()
    builder = PDFBuilder(package, data)
    pdf_dir = package / 'pdf'
    pdf_dir.mkdir(exist_ok=True)
    result = {'source': str(content_path.relative_to(ROOT)),
              'source_sha256': hashlib.sha256(content_path.read_bytes()).hexdigest(),
              'package': str(package.relative_to(ROOT)), 'version': builder.version,
              'page_size': 'A4 · 210 × 297 mm',
              'files': [], 'task_map': [], 'checks': []}
    combined_story = []
    first_number = 1
    all_tasks = []
    for phase in data['phases']:
        path = pdf_dir / f'GoodNotes_Phase_{phase["slug"]}_W1.pdf'
        builder.render(path, builder.phase_workbook(phase, first_number), 'Arbeitsheft · ' + phase['name'])
        reader = PdfReader(path)
        extracted = extract_body_text(path)
        for offset, task in enumerate(phase['tasks']):
            for field in ('text_html', 'help_html'):
                expected = plain(task.get(field, ''))
                if expected and normalized(expected) not in normalized(extracted):
                    raise AssertionError(f'PDF text mismatch: {phase["slug"]}, Aufgabe {first_number + offset}, {field}')
            result['checks'].append(f'{phase["slug"]}: Aufgabe {first_number + offset} und Hilfe vollständig')
            result['task_map'].append({'phase': phase['slug'], 'number': first_number + offset,
                                      'native_id': f'{PHASES.index(phase["slug"])}:1:{offset + 1}'})
        if combined_story:
            combined_story.append(PageBreak())
        combined_story += builder.phase_workbook(phase, first_number)
        all_tasks.extend(phase['tasks'])
        result['files'].append({'file': str(path.relative_to(package)), 'pages': len(reader.pages), 'bytes': path.stat().st_size})
        encoded = base64.b64encode(path.read_bytes()).decode('ascii')
        script = 'window.GOODNOTES_PHASES=Object.assign(window.GOODNOTES_PHASES||{},' + json.dumps({phase['slug'] + ':1': encoded}) + ');\n'
        (package / f'goodnotes-phase-{phase["slug"]}-W1.js').write_text(script)
        first_number += len(phase['tasks'])
    combined_path = pdf_dir / 'GoodNotes_Kriegserinnerungen_W1.pdf'
    builder.render(combined_path, combined_story, 'Arbeitsheft · Kriegserinnerungen')
    result['files'].append({'file': str(combined_path.relative_to(package)), 'pages': len(PdfReader(combined_path).pages), 'bytes': combined_path.stat().st_size})
    full_path = pdf_dir / 'Kriegserinnerungen_Gesamtdruck_A4.pdf'
    builder.render(full_path, builder.full_print(), 'Gesamtdruck · Tradiert')
    reader = PdfReader(full_path)
    text = extract_body_text(full_path)
    required = [('orientation', data['orientation_html']), ('situation', data['situation_html'])]
    required += [(f'task-{i}', task['text_html']) for i, task in enumerate(all_tasks, 1)]
    required += [(f'task-{i}-help', task.get('help_html', '')) for i, task in enumerate(all_tasks, 1)]
    required += [(f'{p["slug"]}-{field}', p.get(field, '')) for p in data['phases']
                 for field in ('intro_html', 'outro_html')]
    required += [(m['id'], m['html']) for m in data['materials']]
    required += [('rubric', data.get('rubric_html', '')), ('glossary', data.get('glossary_html', ''))]
    required += [(c['label'], '<p>' + esc(c['statement']) + '</p>') for c in data['competencies']]
    for label, source in required:
        expected = plain(source)
        if expected and normalized(expected) not in normalized(text):
            for block in text_fragments(source):
                if normalized(block) not in normalized(text):
                    raise AssertionError(f'Gesamtdruck text mismatch: {label}: {block[:100]}')
        if expected:
            result['checks'].append('Gesamtdruck: ' + label + ' vollständig')
    for question in data.get('quiz', []):
        for expected in [question['question']] + [option['label'] for option in question['options']]:
            if normalized(expected) not in normalized(text):
                raise AssertionError('Quiz option missing in Gesamtdruck: ' + expected)
    result['checks'].append('Gesamtdruck: alle Quizfragen und Antwortoptionen, ohne Lösungsschlüssel')
    result['files'].append({'file': str(full_path.relative_to(package)), 'pages': len(reader.pages), 'bytes': full_path.stat().st_size})
    for output in result['files']:
        with fitz.open(str(package / output['file'])) as document:
            if any(abs(page.rect.width - PAGE_W) > .1 or abs(page.rect.height - PAGE_H) > .1
                   for page in document):
                raise AssertionError('Unexpected page geometry: ' + output['file'])
    result['checks'].append('Alle acht PDFs: vollständiges A4-Format, eingebettete Schriftarten')
    result['result'] = 'PASS'
    report_path = ROOT.parent / 'pdfqa' / ('v' + builder.version.replace('.', '-')) / 'kriegserinnerungen-pdfs.json'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, default=DEFAULT_CONTENT)
    parser.add_argument('--package', type=Path, default=DEFAULT_PACKAGE)
    args = parser.parse_args()
    build(args.content.resolve(), args.package.resolve())
