#!/usr/bin/env python3
"""Exploratory snapshot-label sensitivity to exact code text at a different revision."""
import argparse,csv,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import score
HEAD='40626af88bd7df9a5fb80be7b25ac85b122d6c21'

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--index',type=Path,required=True);p.add_argument('--laya',type=Path,required=True);p.add_argument('--gemini',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 qs=[json.loads(x) for x in (HERE/'frozen-v1/questions.jsonl').read_text().splitlines()];events=lambda path:[x for line in path.read_text().splitlines() if line.strip() for x in [json.loads(line)] if x['http_status']==200];l,g=events(a.laya),events(a.gemini)
 if len(l)!=36 or len(g)!=36:raise ValueError('Need 36 successful exchanges')
 idx=score.Index(a.index);files={}
 def alt(q,c):
  if q['kind']=='history':return False
  for unit in q['units']:
   for span in unit['spans']:
    if c['path']!=span['path']:continue
    if c['path'] not in files:files[c['path']]=subprocess.check_output(['git','-C',str(a.repo),'show',f'{HEAD}:{c["path"]}'],text=True)
    text=c['text'];source=files[c['path']];offset=0
    if not text:continue
    while True:
     i=source.find(text,offset)
     if i<0:break
     start=source.count('\n',0,i)+1;end=start+text.count('\n')-(1 if text.endswith('\n') else 0)
     if start<=span['end_line'] and max(start,end)>=span['start_line']:return True
     offset=i+1
  return False
 rows=[]
 try:
  for i,(le,ge) in enumerate(zip(l,g)):
   q=qs[i%12];mode=('vector','keyword','hybrid')[i//12]
   if le['request']!=ge['request'] or q['question']!=le['request']['query']:raise ValueError('Request mismatch')
   candidates=le['request']['candidates'];byid={c['id']:c for c in candidates}
   for cond,ordered in [('none',candidates),('laya',[byid[x['id']] for x in le['response']['results'] if x['accepted']]),('gemini',[byid[x['id']] for x in ge['response']['results'] if x['accepted']])]:
    original=score.score(q,ordered,idx);hits=[];added=[]
    for rank,c in enumerate(ordered[:5],1):
     is_original=bool(original['retrieved'][rank-1]['matched_units']);is_alt=not is_original and alt(q,c)
     if is_original or is_alt:hits.append(rank)
     if is_alt:added.append({'rank':rank,'id':c['id'],'path':c['path'],'displayed_commit':c['commit_sha']})
    if q['kind']=='history':new_precision=original['precision_at_5'];new_recall=original['recall_at_5'];new_rr=original['reciprocal_rank']
    else:new_precision=len(hits)/5;new_recall=float(bool(hits));new_rr=1/hits[0] if hits else 0.0
    rows.append({'question_id':q['id'],'kind':q['kind'],'mode':mode,'condition':cond,'original_p5':original['precision_at_5'],'alternate_p5':new_precision,'original_recall5':original['recall_at_5'],'alternate_recall5':new_recall,'original_rr5':original['reciprocal_rank'],'alternate_rr5':new_rr,'additional_matches':added})
 finally:idx.close()
 agg={}
 for mode in ('vector','keyword','hybrid'):
  for cond in ('none','laya','gemini'):
   sample=[r for r in rows if r['mode']==mode and r['condition']==cond];agg[mode+'_'+cond]={key:sum(r[key] for r in sample)/len(sample) for key in ('original_p5','alternate_p5','original_recall5','alternate_recall5','original_rr5','alternate_rr5')}
 a.output.mkdir(parents=True,exist_ok=True);(a.output/'content-sensitivity.json').write_text(json.dumps({'method':'Snapshot only: a candidate additionally matches if its complete captured text appears verbatim in the snapshot at the same path and overlaps a labeled span there. History question stays occurrence-exact. This is exploratory, not a human-adjudicated ground truth.','aggregates':agg,'per_question':rows},indent=2)+'\n')
 print('Computed exact-content sensitivity for',len(rows),'question-condition scores')
if __name__=='__main__':main()
