#!/usr/bin/env python3
"""Score identical captured candidate pools and validate reranker decisions."""
import argparse,csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run_benchmark as b
BASE=Path(__file__).resolve().parents[1]/'results'
repos=('gittrace','llama_cpp'); modes=b.MODES
questions=b.load_questions()

def load(path):
 return [json.loads(x) for x in path.read_text().splitlines() if x.strip() and json.loads(x)['http_status']==200]
def scored_list(candidates):
 return [{'rank':i,'path':c['path'],'start_line':c['start_line'],'end_line':c['end_line'],'commit':c['commit_sha']} for i,c in enumerate(candidates,1)]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--gittrace-snapshot',type=Path,default=Path('/private/tmp/gittrace-expanded-v2/gittrace'))
 p.add_argument('--llama-snapshot',type=Path,default=Path('/private/tmp/gittrace-expanded-v2/llama'))
 p.add_argument('--laya-dir',type=Path,default=BASE/'expanded-v2-final-laya')
 p.add_argument('--gemini-dir',type=Path,default=BASE/'expanded-v2-final-gemini')
 p.add_argument('--output',type=Path,default=BASE/'expanded-v2-verified')
 p.add_argument('--pilot-metrics',type=Path,default=BASE/'expanded-v2-pilot-baseline/metrics.json')
 args=p.parse_args()
 laya=load(args.laya_dir/'exchanges.jsonl'); gemini=load(args.gemini_dir/'exchanges.jsonl')
 if len(laya)!=54 or len(gemini)!=54: raise ValueError(f'Expected 54 successful exchanges per reranker, got {len(laya)} and {len(gemini)}')
 rows=[]; n=0
 for repo in repos:
  repository=args.gittrace_snapshot if repo=='gittrace' else args.llama_snapshot
  sha=b.head_sha(repository); qs=[q for q in questions if q['repo']==repo]
  metrics=json.loads((args.laya_dir/f'{repo}-metrics.json').read_text())
  if metrics['snapshot']!=sha: raise ValueError('Snapshot revision differs from Laya run')
  for mode in modes:
   for q in qs:
    le,ge=laya[n],gemini[n];n+=1
    if le['request']!=ge['request'] or le['request']['query']!=q['question']: raise ValueError(f'Unmatched pool: {repo}/{mode}/{q["id"]}')
    candidates=le['request']['candidates']; ids=[str(c['id']) for c in candidates]
    if len(ids)!=len(set(ids)): raise ValueError('Duplicate candidate IDs')
    row=b.score_question(q,scored_list(candidates),sha,repository)
    rows.append({'mode':mode,'condition':'none',**row})
    for name,event in (('laya',le),('gemini',ge)):
     result=event['response']['results']; rids=[str(x['id']) for x in result]
     if len(rids)!=len(ids) or set(rids)!=set(ids): raise ValueError(f'Invalid {name} decisions: {q["id"]}')
     original={str(c['id']):c for c in candidates}
     for result_item in result:
      candidate=original[str(result_item['id'])]
      if any(result_item.get(k)!=candidate.get(k) for k in ('path','start_line','end_line','commit_sha')): raise ValueError(f'{name} changed candidate metadata: {q["id"]}')
      if bool(result_item['accepted']) != (result_item['relevance'] in ('direct','related')): raise ValueError(f'{name} accepted flag differs from relevance rubric: {q["id"]}')
     accepted=[x for x in result if x['accepted']]
     row=b.score_question(q,scored_list(accepted),sha,repository)
     if name=='laya':
      previous=next(x for x in metrics['runs'][mode]['questions'] if x['question_id']==q['id'])
      for metric in ('precision_at_5','recall_at_5','reciprocal_rank'):
       if previous[metric]!=row[metric]: raise ValueError(f'Laya CLI and capture score disagree: {repo}/{mode}/{q["id"]}')
     rows.append({'mode':mode,'condition':name,**row})
 lines=['# Expanded corpus: verified retrieval results','','The frozen 18 questions are the original pilot, not a held-out test. The llama.cpp snapshot contains 335 source and header files in one synthetic commit; only 179 have indexed chunks because the inherited models/ ignore rule excludes 156 files under src/models/. Qrels remain sparse and source-authored.','', 'All three conditions use the same captured top-ten pool for each question and retrieval mode. The baseline scores its first five; both rerankers score accepted candidates in response order. Candidate requests and IDs were verified, and Laya capture scores were checked against its CLI logs. P@5 uses five as denominator, recall counts distinct designated spans, and MRR is at five.','', '| Repository | Mode | Condition | P@5 | Recall@5 | MRR@5 |','| --- | --- | --- | ---: | ---: | ---: |']
 for repo in (*repos,'overall'):
  for mode in modes:
   for cond in ('none','laya','gemini'):
    selected=[x for x in rows if (repo=='overall' or x['repo']==repo) and x['mode']==mode and x['condition']==cond];a=b.aggregate(selected)
    lines.append(f'| {repo} | {mode} | {cond} | {a["precision_at_5"]:.3f} | {a["recall_at_5"]:.3f} | {a["mrr"]:.3f} |')
 out=args.output;out.mkdir(parents=True,exist_ok=True)
 (out/'per-question.json').write_text(json.dumps(rows,indent=2)+'\n')
 with (out/'per-question.csv').open('w',newline='') as f:
  fields=['question_id','repo','mode','condition','precision_at_5','recall_at_5','reciprocal_rank','first_relevant_rank']
  writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
 (out/'report.md').write_text('\n'.join(lines)+'\n')
 if args.pilot_metrics.exists():
  pilot=json.loads(args.pilot_metrics.read_text());comparison={}
  for mode in modes:
   prior=pilot['runs'][f'llama_cpp/{mode}/no_rerank']['aggregate']
   expanded=b.aggregate([r for r in rows if r['repo']=='llama_cpp' and r['mode']==mode and r['condition']=='none'])
   comparison[mode]={'pilot':prior,'expanded':expanded,'delta':{k:expanded[k]-prior[k] for k in ('precision_at_5','recall_at_5','mrr')}}
  (out/'pilot-comparison.json').write_text(json.dumps(comparison,indent=2)+'\n')
 print('Verified 54 matched pools and 162 scores; wrote',out)
if __name__=='__main__': main()
