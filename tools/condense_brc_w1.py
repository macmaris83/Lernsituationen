"""Apply the editorial revision of the current BRC W1 assignments once."""
import copy
import hashlib
import html
import json

from check_traditional_paths import InstructionText, capture

REVISION = '2026-12-02.brc-w1'
MERGES = {
    'BRC-LG01-LS01': {6: (7,)},
    'BRC-LG01-LS02': {5: (6, 7), 9: (10,)},
    'BRC-LG05-LS09': {6: (7,)},
}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def apply(root):
    # Reuse the repository's task parser, numbering and SCORM signature utilities.
    from task_slimming import (
        PHASES, VERSION, attr, grouped_card, markdown, minutes, nodes, patch_codec,
        patch_core, payload, replace_spans, signature, strip_times, task_body, task_id,
        text, write_payload,
    )
    from w1_content_patch import SpanParser

    catalog_path = root / 'master-katalog.json'
    catalog = read_json(catalog_path)
    fixtures = root / 'tools/fixtures'
    report_path = fixtures / 'task-slimming-report.json'
    baseline_path = fixtures / 'traditional-path-baseline.json'
    report = read_json(report_path)
    baseline = read_json(baseline_path)
    entries = {item['id']: item for item in report['packages']}
    editorial = read_json(root / 'tools/brc_w1_auftraege.json')
    changed = []

    for item in catalog['packages']:
        key = item['id']
        if key not in editorial:
            continue
        master = root / item['master']
        data_file = master / 'lesson-data.js'
        meta_file = master / 'progress-meta.js'
        data, meta = payload(data_file), payload(meta_file)
        if data.get('brcEditorialRevision') == REVISION:
            continue
        assert set(data['workbooks']) == {'1'}, key
        before = capture(root, item)
        assert before == baseline[key], (key, 'Master differs from the editorial starting point')
        assert set(before['tasks']) == set(meta['tasks']), key
        edits = {int(number): prompt for number, prompt in editorial[key].items()}
        merges = MERGES.get(key, {})
        removed = {number for numbers in merges.values() for number in numbers}
        assert not removed.intersection(edits), key
        number = 0
        old_meta = copy.deepcopy(meta)
        old_tasks = old_meta['tasks']
        tasks, rules = {}, {}
        record = entries[key]
        applied, checks = set(), []
        before_words = after_words = 0
        for phase in PHASES:
            page = phase + '.html'
            source = data['pages'][page]
            frames = nodes(source, 'assignment-frame')
            cards = {int(n.attrs['data-task-number']): source[n.start:n.end] for n in frames}
            before_words += sum(len(text(strip_times(task_body(card))).split()) for card in cards.values())
            historical = {group['id']: group for group in record['groups'][phase]}
            replacements, groups = [], []
            for frame, (old_number, card) in zip(frames, cards.items()):
                if old_number in removed:
                    replacements.append((frame.start, frame.end, ''))
                    continue
                number += 1
                stable_id = task_id(card)
                previous = [card, *(cards[n] for n in merges.get(old_number, ()))]
                duration = sum(minutes(prior) for prior in previous)
                if old_number in edits:
                    applied.add(old_number)
                    first, rest = edits[old_number].split(' ', 1)
                    prompt = f'<p class="assignment-command"><strong class="operator">{html.escape(first)}</strong> {html.escape(rest)}</p>'
                    refs = []
                    for prior in previous:
                        body = task_body(prior)
                        assert not any(n.tag == 'a' for n in SpanParser(body).nodes), (key, old_number, 'Preserve inline links')
                        refs.extend(body[n.start:n.end] for n in nodes(body, 'book-line'))
                    if len(previous) > 1:
                        card, _, _ = grouped_card(previous, number, stable_id, {})
                    body_node, = nodes(card, 'assignment-body')
                    timer_node, = nodes(card, 'assignment-time')
                    timer = card[timer_node.start:timer_node.end]
                    body_end = card.rfind('</', body_node.open_end, body_node.end)
                    body_html = prompt + '\n' + '\n'.join(dict.fromkeys(refs)) + '\n' + timer
                    card = replace_spans(card, [(body_node.open_end, body_end, body_html)])
                card = attr(card, 'data-task-number', number)
                if 'data-task-minutes' in frame.attrs:
                    card = attr(card, 'data-task-minutes', format(duration, 'g'))
                if old_number != number:
                    badges = nodes(card, 'assignment-number')
                    if badges:
                        badge, = badges
                        end = card.rfind('</', badge.open_end, badge.end)
                        card = replace_spans(card, [(badge.open_end, end, str(number))])
                body = task_body(card)
                after_words += len(text(strip_times(body)).split())
                new_signature = signature(body) if old_number in edits else old_tasks[stable_id]['signature']
                card = attr(card, 'data-task-signature', new_signature)
                tasks[stable_id] = dict(old_tasks[stable_id], signature=new_signature)
                current_requirements = [
                    {'id': task_id(prior), 'signature': old_tasks[task_id(prior)]['signature']}
                    for prior in previous
                ]
                if len(previous) > 1 or new_signature != old_tasks[stable_id]['signature']:
                    rules[stable_id] = {'signature': new_signature, 'from': current_requirements}
                original_requirements = [
                    requirement for prior in previous for requirement in historical[task_id(prior)]['from']
                ]
                groups.append({'id': stable_id, 'number': number, 'from': original_requirements, 'minutes': duration})
                checks.append(hashlib.sha256(InstructionText(body).normalized().encode()).hexdigest())
                replacements.append((frame.start, frame.end, card))

            assert 1 <= len(groups) <= 4, (key, phase)
            assert abs(sum(minutes(card) for card in cards.values()) - sum(group['minutes'] for group in groups)) < .001
            updated = replace_spans(source, replacements)
            static = master / page
            markup = static.read_text(encoding='utf-8')
            static_frames = nodes(markup, 'assignment-frame')
            assert len(static_frames) == len(frames), (key, phase)
            for original, local in zip(frames, static_frames):
                assert source[original.start:original.end] == markup[local.start:local.end], (key, phase)
            static.write_text(replace_spans(markup, [
                (local.start, local.end, edit[2]) for local, edit in zip(static_frames, replacements)
            ]), encoding='utf-8')
            data['pages'][page] = updated
            if phase in data.get('sourceTaskCounts', {}):
                data['sourceTaskCounts'][phase] = {'1': len(groups)}
            if phase in data.get('phases', {}):
                data['phases'][phase]['modes']['1']['markdown'] = '\n\n'.join(
                    str(group['number']) + '. ' + markdown(task_body(updated[n.start:n.end])).replace('\n\n', '\n\n   ')
                    for n, group in zip(nodes(updated, 'assignment-frame'), groups)
                )
            record['groups'][phase] = groups
            record['phaseCounts'][phase]['after'] = len(groups)

        assert after_words < before_words, (key, before_words, after_words)
        assert applied == set(edits), (key, set(edits) - applied)
        migration = copy.deepcopy(meta.get('migration') or {})
        previous_rules = migration.get('tasks', {})
        if previous_rules:
            migration.setdefault('stages', []).append({'tasks': previous_rules})
        current_rules = {k: v for k, v in previous_rules.items() if k in tasks and tasks[k]['signature'] == v['signature']}
        current_rules.update(rules)
        migration['tasks'] = current_rules
        data['progressMigration'] = meta['migration'] = migration
        data['brcEditorialRevision'] = REVISION
        data['taskGroupingVersion'] = VERSION
        meta['tasks'] = tasks
        codec = master / 'assets/scorm-codec.js'
        if codec.is_file() and 'dictionary(' in codec.read_text(encoding='utf-8'):
            dictionaries = data.setdefault('legacyTaskDictionaries', [])
            if old_tasks not in dictionaries:
                dictionaries.append(old_tasks)
            meta['legacyTaskDictionaries'] = dictionaries
            patch_codec(codec)

        write_payload(data_file, 'window.SOZPAED', data)
        write_payload(meta_file, 'window.SOZ_PROGRESS_META', meta)
        patch_core(master / 'assets/progress-core.js')
        record.update(changed=True, pdfChanged=True, instructionChecks=checks,
                      editorialBeforeMeta=old_meta, afterMeta=copy.deepcopy(meta))
        captured = capture(root, item)
        for field in set(before) - {'tasks', 'frames'}:
            assert captured[field] == before[field], (key, field)
        baseline[key] = captured
        version = item['version'].split('.')
        version[-1] = str(int(version[-1]) + 1)
        item['version'] = '.'.join(version)
        changed.append(key)

    if changed:
        write_json(catalog_path, catalog)
        write_json(report_path, report)
        write_json(baseline_path, baseline)
        print(f'BRC: redaktionelle W1-Überarbeitung für {len(changed)} Master angewendet.')
