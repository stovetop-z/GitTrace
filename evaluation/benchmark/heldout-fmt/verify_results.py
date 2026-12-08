#!/usr/bin/env python3
"""Verify fmt matched pools, CLI outputs, and recompute metrics."""
import argparse,csv,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import score as s
sys.path.insert(0,str(HERE.parent));import run_benchmark as old

def read(path):return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
def aggregate(rows):
 n=len(rows)
 return {'questions':n,'precision_at_5':sum(x['precision_at_5'] for x in rows)/n,'recall_at_5':sum(x['recall_at_5'] for x in rows)/n,'mrr_at_5':sum(x['reciprocal_rank'] for x in rows)/n}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--laya-dir',type=Path,required=True);p.add_argument('--gemini-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 qs=read(HERE/'frozen-v1/questions.jsonl');la=read(a.laya_dir/'exchanges.jsonl');ge=read(a.gemini_dir/'exchanges.jsonl');l=[x for x in la if x['http_status']==200];g=[x for x in ge if x['http_status']==200]
 if len(l)!=36 or len(g)!=36:raise ValueError(f'Expected 36 successful exchanges per reranker, got {len(l)} and {len(g)}')
 idx=s.Index(a.index);rows=[];i=0
 try:
  for mode in ('vector','keyword','hybrid'):
   for q in qs:
    left,right=l[i],g[i];i+=1
    if left['request']!=right['request'] or left['request']['query']!=q['question']:raise ValueError(f'Unmatched candidate pool {mode}/{q["id"]}')
    candidates=left['request']['candidates'];ids=[str(c['id']) for c in candidates];original={str(c['id']):c for c in candidates}
    if len(ids)!=len(set(ids)) or len(ids)!=10:raise ValueError(f'Unexpected candidate pool {mode}/{q["id"]}')
    base=s.score(q,candidates,idx);rows.append({'mode':mode,'condition':'none',**base})
    for name,event in (('laya',left),('gemini',right)):
     result=event['response']['results'];rids=[str(c['id']) for c in result]
     if len(rids)!=len(ids) or set(rids)!=set(ids):raise ValueError('Decision IDs differ')
     for r in result:
      c=original[str(r['id'])]
      if any(r.get(k)!=c.get(k) for k in ('path','start_line','end_line','commit_sha')):raise ValueError('Decision metadata differs')
      if bool(r['accepted'])!=(r['relevance'] in ('direct','related')):raise ValueError('Invalid accepted flag')
     accepted=[original[str(x['id'])] for x in result if x['accepted']]
     scored=s.score(q,accepted,idx);rows.append({'mode':mode,'condition':name,**scored})
     if name=='laya':
      logs=sorted(a.laya_dir.glob(f'{mode}-{q["id"]}-attempt-*.log'));valid=[x for x in logs if re.search(r'^Reranker accepted \d+/\d+ candidates as relevant\.$',x.read_text(),re.M)]
      if not valid:raise ValueError('No successful Laya CLI log')
      parsed=old.parse_outputs(valid[-1].read_text(),[q])[q['id']]
      def sig(c):return (c['path'],c['start_line'],c['end_line'],c.get('commit_sha',c.get('commit')))
      if list(map(sig,parsed))!=list(map(sig,accepted[:5])):raise ValueError(f'Laya CLI mismatch {mode}/{q["id"]}')
 finally:idx.close()
 out=a.output;out.mkdir(parents=True,exist_ok=True);(out/'per-question.json').write_text(json.dumps(rows,indent=2)+'\n')
 fields=['question_id','kind','mode','condition','precision_at_5','recall_at_5','reciprocal_rank','first_relevant_rank','historical_complete_at_5']
 with (out/'per-question.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
 table={}
 for mode in ('vector','keyword','hybrid'):
  for cond in ('none','laya','gemini'):table[mode+'_'+cond]=aggregate([r for r in rows if r['mode']==mode and r['condition']==cond])
 result={'aggregates':table,'failed_exchange_counts':{'laya':len(la)-len(l),'gemini':len(ge)-len(g)},'matched_pools':36,'scored_question_conditions':len(rows)};(out/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
 lines=['# fmt held-out evaluation','','Twelve source-authored questions were reviewed through project-owner agreement with an AI assessment, not blinded independent labeling. The C++ corpus spans 100 shallow-history commits. Relevance uses indexed occurrences at the designated commit and overlapping lines. Unmatched candidates may be unjudged. Snapshot questions have one designated evidence unit; the historical question has separate before and after units, and completeness requires both. A match can contain only partial evidence and does not establish answer correctness.','','| Mode | Condition | P@5 | Recall@5 | MRR@5 |','| --- | --- | ---: | ---: | ---: |']
 for mode in ('vector','keyword','hybrid'):
  for cond in ('none','laya','gemini'):
   z=table[mode+'_'+cond];lines.append(f'| {mode} | {cond} | {z["precision_at_5"]:.3f} | {z["recall_at_5"]:.3f} | {z["mrr_at_5"]:.3f} |')
 lines+=['','Each comparison uses the same captured ten candidates; baseline scores its first five. Reranker output scores up to five accepted candidates. P@5 divides by five even when fewer are accepted; MRR is at five. See per-question.csv for historical completeness and individual results.','',f'Verified 36 matched pools and {len(rows)} scores. Failed exchanges (not scored): Laya {len(la)-len(l)}, Gemini {len(ge)-len(g)}.']
 (out/'report.md').write_text('\n'.join(lines)+'\n');print('Verified 36 matched pools and',len(rows),'scores')
if __name__=='__main__':main()
