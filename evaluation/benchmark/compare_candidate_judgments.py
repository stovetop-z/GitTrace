#!/usr/bin/env python3
"""Join manually reviewed question/candidate labels to paired reranker decisions."""
import json
from collections import Counter, defaultdict
from pathlib import Path

base = Path(__file__).resolve().parent
questions = {q['question']: q for q in map(json.loads, (base/'frozen-v1/questions.jsonl').read_text().splitlines())}
labels = {}
for path in sorted((base/'judgments').glob('*-all-modes.json')):
    document = json.loads(path.read_text())
    for row in document['candidates']:
        key = (document['question_id'], str(row['id']))
        if key in labels or row['label'] not in ('direct', 'related', 'irrelevant'):
            raise ValueError(f'duplicate or invalid label: {key}')
        labels[key] = row
captures = {}
for backend in ('laya', 'gemini'):
    captures[backend] = [json.loads(line) for line in
                         (base/f'results/frozen-v1-{backend}/exchanges-main.jsonl').read_text().splitlines()]
if len(captures['laya']) != 54 or len(captures['gemini']) != 54:
    raise ValueError('Expected 54 paired exchanges per backend')
seen = set()
counts = {b: Counter() for b in captures}
per_question = defaultdict(lambda: {b: Counter() for b in captures})
rows = []
for index, (left, right) in enumerate(zip(captures['laya'], captures['gemini'])):
    if left['http_status'] != 200 or right['http_status'] != 200 or left['request'] != right['request']:
        raise ValueError(f'Unpaired or failed exchange {index + 1}')
    q = questions[left['request']['query']]
    repo = q['repo']
    mode = ('vector', 'keyword', 'hybrid')[(index % 27) // 9]
    decisions = {b: {str(x['id']): x for x in e['response']['results']}
                 for b, e in (('laya', left), ('gemini', right))}
    for c in left['request']['candidates']:
        key = (q['id'], str(c['id']))
        if key not in labels:
            raise ValueError(f'Missing judgment: {key}')
        seen.add(key)
        label = labels[key]
        gold = label['label'] != 'irrelevant'
        row = {'question_id': q['id'], 'repo': repo, 'mode': mode, 'candidate_id': str(c['id']),
               'path': c['path'], 'start_line': c['start_line'], 'end_line': c['end_line'],
               'commit_sha': c['commit_sha'], 'label': label['label'], 'reason': label['reason']}
        for b in captures:
            d = decisions[b][str(c['id'])]
            accepted = bool(d['accepted'])
            bucket = ('TP' if gold else 'FP') if accepted else ('FN' if gold else 'TN')
            counts[b][bucket] += 1
            per_question[q['id']][b][bucket] += 1
            row[b] = {'relevance': d['relevance'], 'confidence': d['confidence'],
                      'accepted': accepted, 'outcome': bucket}
        rows.append(row)
if seen != set(labels):
    raise ValueError(f'Extra or missing judgments: {set(labels) ^ seen}')
def metrics(c):
    tp, fp, fn, tn = (c[k] for k in ('TP', 'FP', 'FN', 'TN'))
    total = tp+fp+fn+tn
    return {'n': total, 'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            'agreement': (tp+tn)/total if total else None,
            'precision': tp/(tp+fp) if tp+fp else None,
            'recall': tp/(tp+fn) if tp+fn else None}
result = {'scope': 'candidate occurrences; repeated question/candidate pairs across retrieval modes are counted again',
          'judgment_type': 'Codex-authored manual review; not independent human labels; review not blinded to prior results',
          'unique_question_candidate_pairs': len(seen), 'candidate_occurrences': len(rows),
          'overall': {b: metrics(counts[b]) for b in captures},
          'per_question': {q: {b: metrics(c[b]) for b in captures} for q, c in sorted(per_question.items())},
          'candidates': rows}
out = base/'results/candidate-judgment-comparison.json'
out.write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({k: result[k] for k in ('unique_question_candidate_pairs', 'candidate_occurrences', 'overall')}, indent=2))
