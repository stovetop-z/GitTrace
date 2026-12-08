#!/usr/bin/env python3
"""Verify stored scores and aggregate tables against logs and captured requests."""
import argparse
import hashlib
import json
import math
import sqlite3
import subprocess
from pathlib import Path
from run_benchmark import load_questions, parse_outputs, score_question, aggregate

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--gittrace-snapshot',type=Path,required=True)
p.add_argument('--llama-snapshot',type=Path,required=True)
args=p.parse_args()
REPOS = {'gittrace': args.gittrace_snapshot.resolve(), 'llama_cpp': args.llama_snapshot.resolve()}
HEADS = {'gittrace': '55aa19664c71ab3f481ad680e4e4a0d255b9c7a6',
         'llama_cpp': '36724776ba535fea35412a51b8441287c8c31725'}
METRICS = ('precision_at_5', 'recall_at_5', 'reciprocal_rank')

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()

def near(a,b): return math.isclose(a,b,abs_tol=1e-10)

def check_rows(expected, actual, label):
    expected = {r['question_id']: r for r in expected}
    actual = {r['question_id']: r for r in actual}
    if expected.keys() != actual.keys(): raise ValueError(f'{label}: question mismatch')
    for qid in expected:
        for m in METRICS:
            if not near(expected[qid][m], actual[qid][m]):
                raise ValueError(f'{label}/{qid}/{m}: {expected[qid][m]} != {actual[qid][m]}')

def check_aggregate(data, rows, label):
    computed = aggregate(rows)
    for m in ('precision_at_5', 'recall_at_5', 'mrr'):
        if not near(data[m], computed[m]): raise ValueError(f'{label}: aggregate {m} mismatch')

questions=load_questions(); qs={q['question']:q for q in questions}; captures={}; results={}
for name,repo in REPOS.items():
    if not repo.is_dir(): raise ValueError(f'Missing snapshot: {repo}; see reproduction instructions')
    head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    if head != HEADS[name]: raise ValueError(f'Unexpected snapshot for {name}: {head}')
for backend in ('laya','gemini'):
    directory=BASE/'results'/('frozen-v1-'+backend)
    captures[backend]=[json.loads(line) for line in (directory/'exchanges-main.jsonl').read_text().splitlines()]
    results[backend]=json.loads((directory/'metrics.json').read_text())
    if len(captures[backend])!=54: raise ValueError(f'{backend}: expected 54 exchanges')
for i,(a,b) in enumerate(zip(captures['laya'],captures['gemini'])):
    if a['request']!=b['request'] or a['http_status']!=200 or b['http_status']!=200:
        raise ValueError(f'Unmatched or failed exchange {i+1}')
    q=qs[a['request']['query']];repo=q['repo'];mode=('vector','keyword','hybrid')[(i%27)//9]
    candidates=a['request']['candidates']
    expected_baseline=[{'rank':j+1,'path':c['path'],'start_line':c['start_line'],
                        'end_line':c['end_line'],'commit':c['commit_sha']} for j,c in enumerate(candidates)]
    for backend,ex in (('laya',a),('gemini',b)):
        for state in ('no_rerank','rerank'):
            if state=='no_rerank': retrieved=expected_baseline
            else:
                accepted=[c for c in ex['response']['results'] if c['accepted']][:5]
                retrieved=[{'rank':j+1,'path':c['path'],'start_line':c['start_line'],
                            'end_line':c['end_line'],'commit':c['commit_sha']} for j,c in enumerate(accepted)]
            row=score_question(q,[dict(c) for c in retrieved],HEADS[repo],REPOS[repo])
            stored=next(x for x in results[backend]['runs'][f'{repo}/{mode}/{state}']['questions'] if x['question_id']==q['id'])
            check_rows([row],[stored],f'{backend}/{repo}/{mode}/{state}')
for backend,data in results.items():
    for key,run in data['runs'].items():check_aggregate(run['aggregate'],run['questions'],backend+'/'+key)
    for repo in ('gittrace','llama_cpp','overall'):
        for mode in ('vector','keyword','hybrid'):
            for state in ('no_rerank','rerank'):
                rows=[r for run in data['runs'].values() if run['mode']==mode and run['reranking']==(state=='rerank') and (repo=='overall' or run['repo']==repo) for r in run['questions']]
                check_aggregate(data['aggregates'][repo][f'{mode}_{state}'],rows,f'{backend}/{repo}/{mode}/{state}')
for repo in ('gittrace','llama_cpp'):
    subset=[q for q in questions if q['repo']==repo]
    for mode in ('vector','keyword','hybrid'):
        log=(BASE/'results/frozen-v1-laya'/f'{repo}-{mode}-no_rerank.log').read_text()
        parsed=parse_outputs(log,subset)
        for q in subset:
            ex=next(x for i,x in enumerate(captures['laya']) if x['request']['query']==q['question'] and ('vector','keyword','hybrid')[(i%27)//9]==mode)
            actual=[(x['path'],x['start_line'],x['end_line'],x['commit']) for x in parsed[q['id']]]
            expected=[(x['path'],x['start_line'],x['end_line'],x['commit_sha']) for x in ex['request']['candidates']]
            if actual!=expected:raise ValueError(f'{repo}/{mode}/{q["id"]}: baseline pool differs')

ab=json.loads((BASE/'results/frozen-v1-ablations/metrics.json').read_text())
for key,run in ab['runs'].items():
    repo=run['repo']; subset=[q for q in questions if q['repo']==repo]
    log=(BASE/'results/frozen-v1-ablations'/run['log']).read_text()
    parsed=parse_outputs(log,subset)
    rows=[score_question(q,parsed[q['id']],HEADS[repo],REPOS[repo]) for q in subset]
    check_rows(rows,run['questions'],key);check_aggregate(run['aggregate'],rows,key)

models=json.loads((BASE/'results/frozen-v1-model-ablation/metrics.json').read_text())
subset=[q for q in questions if q['repo']=='gittrace']
for name,run in models['runs'].items():
    log=(BASE/'results/frozen-v1-model-ablation'/run['log']).read_text();parsed=parse_outputs(log,subset)
    rows=[score_question(q,parsed[q['id']],HEADS['gittrace'],REPOS['gittrace']) for q in subset]
    check_rows(rows,run['questions'],name);check_aggregate(run['aggregate'],rows,name)
meta=json.loads((BASE/'results/frozen-v1-model-ablation/index-metadata.json').read_text())
if meta['jina']['chunk_metadata_sha256']!=meta['bge']['chunk_metadata_sha256']:
    raise ValueError('Model chunk metadata differ')
judgment=json.loads((BASE/'results/candidate-judgment-comparison.json').read_text())
for backend in ('laya','gemini'):
    counts={k:0 for k in ('TP','FP','FN','TN')}
    for row in judgment['candidates']:counts[row[backend]['outcome']]+=1
    if any(judgment['overall'][backend][k]!=v for k,v in counts.items()):raise ValueError('Judgment totals differ')
config=json.loads((BASE/'results/frozen-v1-laya/run-config.json').read_text())
if sha(BASE/'results/frozen-v1-preserved/GitTrace-macos-arm64')!=config['binary_sha256']:
    raise ValueError('Preserved executable hash differs')
for repo,file_name,expected_chunks in [('gittrace','gittrace.sqlite',417),('llama_cpp','llama.sqlite',2846)]:
    index=BASE/'results/frozen-v1-preserved'/file_name
    with sqlite3.connect(index.as_uri()+'?mode=ro',uri=True) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError(f'{repo}: damaged index')
        if db.execute('select count(*) from chunks').fetchone()[0]!=expected_chunks:raise ValueError(f'{repo}: wrong index size')
        manifest=db.execute("select value from manifest where key='fingerprint'").fetchone()[0]
        if not manifest.endswith(';head='+HEADS[repo]):raise ValueError(f'{repo}: wrong index snapshot')
print('Verified 54 paired pools, 216 reranker/baseline question scores, 144 ablation scores, 18 model scores, aggregates, judgment totals, and executable hash.')
