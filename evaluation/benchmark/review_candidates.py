#!/usr/bin/env python3
"""Blind, resumable review of the frozen benchmark's retrieved candidates."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
QUESTIONS = BASE / 'frozen-v1/questions.jsonl'
CAPTURES = BASE / 'results/frozen-v1-laya/exchanges-main.jsonl'
GEMINI = BASE / 'results/frozen-v1-gemini/exchanges-main.jsonl'
DEFAULT_OUTPUT = BASE / 'judgments/human-review.json'
LABELS = {'d': 'direct', 'r': 'related', 'i': 'irrelevant'}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_pool():
    questions = [json.loads(line) for line in QUESTIONS.read_text().splitlines() if line.strip()]
    by_question = {q['question']: q for q in questions}
    items = {}
    exchanges = [json.loads(line) for line in CAPTURES.read_text().splitlines() if line.strip()]
    for exchange in exchanges:
        if exchange['http_status'] != 200:
            raise ValueError('The candidate capture contains a failed request.')
        question = by_question[exchange['request']['query']]
        for candidate in exchange['request']['candidates']:
            key = (question['id'], str(candidate['id']))
            item = {'question_id': question['id'], 'question': question['question'],
                    'repo': question['repo'], 'id': str(candidate['id']),
                    'path': candidate['path'], 'start_line': candidate['start_line'],
                    'end_line': candidate['end_line'], 'commit_sha': candidate['commit_sha'],
                    'text': candidate['text']}
            if key in items and items[key] != item:
                raise ValueError(f'Candidate identity or text changed for {key}.')
            items[key] = item
    return questions, items, exchanges


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent,
                                         prefix=path.name + '.', delete=False) as stream:
            temp_path = stream.name
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


def compare(data: dict, questions: list, items: dict, left: list) -> None:
    right = [json.loads(line) for line in GEMINI.read_text().splitlines() if line.strip()]
    if len(left) != len(right):
        raise ValueError('Laya and Gemini capture lengths differ.')
    by_question = {q['question']: q for q in questions}
    counts = {'Laya': Counter(), 'Gemini': Counter()}
    reviewed = data['judgments']
    for a, b in zip(left, right):
        if a['http_status'] != 200 or b['http_status'] != 200 or a['request'] != b['request']:
            raise ValueError('Captured requests do not match, or a request failed.')
        qid = by_question[a['request']['query']]['id']
        decisions = {name: {str(r['id']): r for r in ex['response']['results']}
                     for name, ex in [('Laya', a), ('Gemini', b)]}
        for c in a['request']['candidates']:
            cid = str(c['id'])
            label = reviewed.get(f'{qid}:{cid}')
            if not label:
                continue
            positive = label['label'] != 'irrelevant'
            for name in counts:
                prediction = decisions[name][cid]['accepted']
                counts[name]['TP' if prediction and positive else 'FP' if prediction
                             else 'FN' if positive else 'TN'] += 1
    print(f"Reviewed {len(reviewed)} / {len(items)} unique pairs. Repeated pairs count once per retrieval mode below.")
    for name, c in counts.items():
        total = sum(c.values())
        accuracy = f'{(c["TP"] + c["TN"]) / total:.1%}' if total else 'n/a'
        print(f'{name}: n={total}, agreement={accuracy}, TP={c["TP"]}, FP={c["FP"]}, FN={c["FN"]}, TN={c["TN"]}')
    if len(reviewed) < len(items):
        print('Partial review: these numbers describe only labeled pairs, not the complete benchmark.')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT,
                        help='Review JSON file; use a different file for each reviewer.')
    parser.add_argument('--reviewer', default=None, help='Reviewer name, recorded in a new review file.')
    parser.add_argument('--question', help='Review one question ID, e.g. gt-01 or llama-03.')
    parser.add_argument('--revisit', action='store_true', help='Also show previously labeled candidates.')
    parser.add_argument('--compare', action='store_true', help='Show reranker agreement for saved labels; no review prompt.')
    args = parser.parse_args()
    questions, items, exchanges = load_pool()
    fingerprints = {'questions_sha256': digest(QUESTIONS), 'candidate_capture_sha256': digest(CAPTURES)}
    if args.output.exists():
        data = json.loads(args.output.read_text())
        if data.get('version') != 1 or data.get('inputs') != fingerprints:
            raise ValueError('Review file does not match these benchmark inputs; choose another output file.')
        if args.reviewer is not None and data['reviewer'] != args.reviewer:
            raise ValueError('Reviewer name does not match the existing file; choose another output file.')
    else:
        if args.compare:
            raise ValueError('No saved review exists at the selected output path.')
        data = {'version': 1, 'reviewer': args.reviewer or 'human reviewer',
                'inputs': fingerprints, 'judgments': {}}
    for key, judgment in data['judgments'].items():
        if ':' not in key or tuple(key.split(':', 1)) not in items or judgment.get('label') not in LABELS.values():
            raise ValueError(f'Invalid or unknown saved judgment: {key}')
    if args.compare:
        compare(data, questions, items, exchanges)
        return 0
    if args.question and args.question not in {q['id'] for q in questions}:
        raise ValueError(f'Unknown question ID: {args.question}')
    print('Direct: contains requested evidence. Related: useful context or dependency. Irrelevant: does not help answer.')
    print('Judge the displayed snippet itself, including historical snippets. Reranker decisions are hidden.')
    print('Commands: d=direct, r=related, i=irrelevant, s=skip, b=previous, q=quit. Saves after each label.')
    ordered = []
    for q in questions:
        if args.question and q['id'] != args.question:
            continue
        subset = [item for key, item in items.items() if key[0] == q['id']]
        random.Random(f"frozen-v1:{q['id']}").shuffle(subset)
        ordered.extend(subset)
    pos = 0
    while pos < len(ordered):
        item = ordered[pos]
        key = f"{item['question_id']}:{item['id']}"
        existing = data['judgments'].get(key)
        if existing and not args.revisit:
            pos += 1
            continue
        complete = sum(f"{i['question_id']}:{i['id']}" in data['judgments'] for i in ordered)
        print(f"\n{'=' * 72}\n{item['question_id']} ({item['repo']}) | reviewed {complete}/{len(ordered)}")
        print(f"Question: {item['question']}\nCandidate {item['id']}: {item['path']}:{item['start_line']}-{item['end_line']}")
        print(f"Commit: {item['commit_sha']}\n{'-' * 72}\n{item['text']}\n{'-' * 72}")
        if existing:
            print(f"Your saved label: {existing['label']} | note: {existing.get('reason', '')}")
        while True:
            choice = input('Label [d/r/i/s/b/q]: ').strip().lower()
            if choice in LABELS:
                reason = input('Optional note (Enter to skip): ').strip()
                data['judgments'][key] = {'question_id': item['question_id'], 'id': item['id'],
                    'label': LABELS[choice], 'reason': reason,
                    'reviewed_at_utc': datetime.now(timezone.utc).isoformat()}
                save(args.output, data)
                pos += 1
                break
            if choice == 's':
                pos += 1
                break
            if choice == 'b':
                if pos == 0:
                    print('Already at the first candidate.')
                else:
                    pos -= 1
                    # Explicit back navigation must display a saved judgment.
                    args.revisit = True
                    break
            elif choice == 'q':
                print(f'Saved review: {args.output}' if args.output.exists() else 'No labels saved yet.')
                return 0
            else:
                print('Enter d, r, i, s, b, or q.')
    print(f"\nFinished this pass. Saved {len(data['judgments'])} / {len(items)} unique labels to {args.output}.")
    print('Run again to review skipped candidates, or add --revisit to change labels.')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (EOFError, KeyboardInterrupt):
        print('\nStopped. Previously entered labels were saved.')
        raise SystemExit(0)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f'Review error: {exc}')
        raise SystemExit(1)
