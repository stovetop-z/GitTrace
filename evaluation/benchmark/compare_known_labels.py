#!/usr/bin/env python3
"""Compare captured decisions with positive evidence spans; never infer negatives."""
import argparse
import json
from collections import Counter
from pathlib import Path
from run_benchmark import load_questions, score_question

parser = argparse.ArgumentParser()
parser.add_argument('exchanges', type=Path)
parser.add_argument('--gittrace-snapshot', type=Path, required=True)
parser.add_argument('--llama-snapshot', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
repos = {'gittrace': args.gittrace_snapshot.resolve(), 'llama_cpp': args.llama_snapshot.resolve()}
heads = {'gittrace': '55aa19664c71ab3f481ad680e4e4a0d255b9c7a6',
         'llama_cpp': '36724776ba535fea35412a51b8441287c8c31725'}
questions = {q['question']: q for q in load_questions()}
counts = Counter()
rows = []
for line_number, line in enumerate(args.exchanges.read_text().splitlines(), 1):
    exchange = json.loads(line)
    if exchange['http_status'] != 200:
        counts['failed_exchanges'] += 1
        continue
    question = questions[exchange['request']['query']]
    repo = question['repo']
    decisions = {str(x['id']): x for x in exchange['response']['results']}
    for c in exchange['request']['candidates']:
        decision = decisions.get(str(c['id']))
        if decision is None:
            counts['missing_decisions'] += 1
            continue
        candidate = {'rank': 1, 'path': c['path'], 'start_line': c['start_line'],
                     'end_line': c['end_line'], 'commit': c['commit_sha']}
        match = score_question(question, [candidate], heads[repo], repos[repo])['retrieved'][0]
        positive = match['relevant']
        accepted = bool(decision['accepted'])
        status = 'positive_span_overlap' if positive else 'unjudged'
        counts[f'{status}_{"accepted" if accepted else "rejected"}'] += 1
        rows.append({'exchange_line': line_number, 'question_id': question['id'],
                     'candidate_id': c['id'], 'path': c['path'], 'start_line': c['start_line'],
                     'end_line': c['end_line'], 'commit': c['commit_sha'],
                     'gold_status': status, 'matched_qrels': match['matched_qrels'],
                     'model_relevance': decision['relevance'],
                     'confidence': decision['confidence'], 'accepted': accepted})
args.output.write_text(json.dumps({'counts': dict(counts), 'candidates': rows}, indent=2) + '\n')
print(json.dumps(counts, indent=2))
