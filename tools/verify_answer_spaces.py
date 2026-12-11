#!/usr/bin/env python3
"""Verify the writing and calculation areas of the exported BRC PDFs."""

import argparse
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
import re

import fitz


PHASES = {'informieren', 'planen', 'entscheiden', 'durchfuehren', 'bewerten', 'reflektieren'}
PACKAGES = ({f'BRC-LG01-LS{n:02}' for n in range(1, 7)}
            | {f'BRC-LG05-LS{n:02}' for n in range(4, 11)})
LABEL = re.compile(r'(Schreibraum|Rechenraum)\s*·\s*Aufgabe\s+(\d+)')
ROW_COLOR = (0x74, 0x89, 0x97)
GRID_COLOR = (0x84, 0x99, 0xA5)
PT_PER_MM = 72 / 25.4
ROW_SPACING = 7 * PT_PER_MM
SPACING_TOLERANCE = 1.4
MIN_WIDTH = 100 * PT_PER_MM
MIN_GRID_COLUMNS = 10


def require(condition, message):
    if not condition:
        raise ValueError(message)


def matches_color(color, rgb):
    return color is not None and len(color) == 3 and all(
        abs(component * 255 - channel) <= 2 for component, channel in zip(color, rgb)
    )


def pdf_labels(page):
    flags = fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES
    for block in page.get_text('dict', flags=flags)['blocks']:
        for line in block.get('lines', ()):
            text = ''.join(span['text'] for span in line['spans']).strip()
            match = LABEL.fullmatch(text)
            if match:
                yield line['bbox'][1], ('grid' if match[1] == 'Rechenraum' else 'lines'), int(match[2])


def path_boxes(drawing):
    for item in drawing['items']:
        if item[0] == 're':
            yield item[1]
        if item[0] == 'qu':
            yield item[1].rect
        if item[0] == 'l':
            a, b = item[1:]
            yield fitz.Rect(min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y))


def pdf_vectors(page):
    rows = []
    columns = []
    for drawing in page.get_drawings():
        colors = (drawing.get('color'), drawing.get('fill'))
        row_path = any(matches_color(color, ROW_COLOR) for color in colors)
        column_path = any(matches_color(color, GRID_COLOR) for color in colors)
        if not (row_path or column_path):
            continue
        for box in path_boxes(drawing):
            if row_path and box.width >= MIN_WIDTH and box.height <= 3:
                rows.append(((box.y0 + box.y1) / 2, box.x0, box.x1))
            if column_path and box.height >= ROW_SPACING * 0.6 and box.width <= 3:
                columns.append(((box.x0 + box.x1) / 2, box.y0, box.y1))
    return rows, columns


def unique_points(points, tolerance=0.8):
    unique = []
    for point in sorted(points):
        if not unique or point - unique[-1] > tolerance:
            unique.append(point)
    return unique


def check_grid_row(row, columns, label):
    y, x0, x1 = row
    xs = unique_points(x for x, top, bottom in columns
                       if x0 - 1 <= x <= x1 + 1 and top < y - ROW_SPACING * 0.65 and bottom >= y - 2)
    require(len(xs) >= MIN_GRID_COLUMNS, f'{label}: nur {len(xs)} vertikale Karolinien')
    require(all(abs(b - a - ROW_SPACING) <= SPACING_TOLERANCE for a, b in zip(xs, xs[1:])),
            f'{label}: vertikale Linien bilden kein 7-mm-Raster')


def mark_rows(labels, rows_by_page, name):
    starts = [(p, y) for p, y, _, _ in labels]
    result = [[] for _ in starts]
    for page, rows in rows_by_page.items():
        previous_y = None
        for y, x0, x1 in sorted(rows):
            if previous_y is not None and abs(y - previous_y) <= 0.8:
                continue
            previous_y = y
            i = bisect_right(starts, (page, y)) - 1
            require(i >= 0, f'{name} Seite {page + 1}: Schreiblinie vor dem ersten Aufgabenlabel')
            result[i].append((page, (y, x0, x1)))
    return result


def inspect_pdf(root, entry):
    name = f'{entry["id"]} · {entry["file"]}'
    file = root / entry['master'] / entry['file']
    labels = []
    rows_by_page = {}
    columns_by_page = {}
    with fitz.open(file) as document:
        for p, page in enumerate(document):
            require(abs(page.rect.width - 210 * PT_PER_MM) <= 2 and abs(page.rect.height - 297 * PT_PER_MM) <= 2,
                    f'{name} Seite {p + 1}: Seitenformat {page.rect.width:.1f}×{page.rect.height:.1f} pt statt A4')
            labels.extend((p, y, area, number) for y, area, number in pdf_labels(page))
            rows_by_page[p], columns_by_page[p] = pdf_vectors(page)
    labels.sort()
    expected = [(task['answerSpace']['area'], task['number']) for task in entry['tasks']]
    actual = [(area, number) for _, _, area, number in labels]
    require(actual == expected, f'{name}: Aufgabenlabels {actual!r}, erwartet {expected!r}')
    all_rows = mark_rows(labels, rows_by_page, name)
    for task, (first_page, label_y, area, number), rows in zip(entry['tasks'], labels, all_rows):
        wanted = task['answerSpace']['lines']
        label = f'{name} · Aufgabe {number}'
        require(isinstance(wanted, int) and not isinstance(wanted, bool) and wanted > 0,
                f'{label}: keine positive Sollzeilenzahl im Exportplan')
        require(len(rows) == wanted, f'{label}: {len(rows)} gedruckte Zeilen, erwartet {wanted}')
        require(rows[0][0] == first_page and 0 < rows[0][1][0] - label_y < 60,
                f'{label}: Aufgabenlabel und erste Zeile stehen nicht zusammen')
        for (page_a, a), (page_b, b) in zip(rows, rows[1:]):
            if page_a == page_b:
                require(abs(b[0] - a[0] - ROW_SPACING) <= SPACING_TOLERANCE,
                        f'{label} Seite {page_b + 1}: Zeilenabstand {b[0] - a[0]:.1f} pt statt 7 mm')
        if area == 'grid':
            for page, row in rows:
                check_grid_row(row, columns_by_page[page], f'{label} Seite {page + 1}')
    return len(expected), sum(map(len, all_rows)), sum(area == 'grid' for area, _ in expected)


def check_plan(plan):
    groups = defaultdict(list)
    for entry in plan:
        if entry['id'] in PACKAGES:
            groups[entry['id']].append(entry)
    require(groups.keys() == PACKAGES, f'Exportplan ohne BRC-Pakete: {sorted(PACKAGES - groups.keys())}')
    for pack, entries in groups.items():
        phases = {entry.get('phase') for entry in entries if entry['kind'] == 'phase'}
        kinds = [entry['kind'] for entry in entries]
        paths = {entry['file'] for entry in entries}
        require(phases == PHASES and kinds.count('phase') == 6 and kinds.count('workbook') == 1
                and kinds.count('print') == 1 and len(entries) == len(paths) == 8,
                f'{pack}: erwartet sechs Phasen-PDFs, Arbeitsheft und Gesamtdruck')
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args()
    groups = check_plan(json.loads(args.plan.read_text(encoding='utf-8')))
    errors = []
    total_tasks = total_rows = total_grids = 0
    for package, entries in sorted(groups.items()):
        for entry in entries:
            try:
                n_tasks, n_rows, n_grids = inspect_pdf(args.root, entry)
                total_tasks += n_tasks
                total_rows += n_rows
                total_grids += n_grids
            except (ValueError, KeyError, OSError) as exc:
                errors.append(str(exc))
        if not any(error.startswith(package) for error in errors):
            print(f'{package}: alle acht A4-PDFs mit passenden Antwortflächen geprüft')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'{len(groups) * 8} PDFs · {total_tasks} Aufgabenflächen · {total_rows} gedruckte Zeilen · {total_grids} Karoflächen')


if __name__ == '__main__':
    main()
