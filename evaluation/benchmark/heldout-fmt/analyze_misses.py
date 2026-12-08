#!/usr/bin/env python3
"""Explore evidence ranks and a matched lineage-decay ablation on fmt misses."""
import argparse,json,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE.parent));import run_benchmark as b
MISSES={'fmt-01','fmt-02','fmt-03','fmt-06','fmt-07','fmt-10','fmt-12'}

def rank_matches(q,candidates,lookup,occurrences):
 first={u['id']:None for u in q['units']};ambiguous=[];unmapped=[]
 for c in candidates:
  ids=lookup.get((c['path'],c['start_line'],c['end_line'],c['commit']),[])
  if not ids:unmapped.append(c['rank']);continue
  for u in q['units']:
   matched=[]
   for cid in ids:
    found=False
    for span in u['spans']:
     if c['path']==span['path'] and c['start_line']<=span['end_line'] and c['end_line']>=span['start_line'] and (cid,span['commit'],span['path']) in occurrences:found=True;break
    matched.append(found)
   if any(matched) and not all(matched):ambiguous.append({'rank':c['rank'],'unit':u['id'],'candidate_ids':ids})
   if all(matched) and matched and first[u['id']] is None:first[u['id']]=c['rank']
 return {'first_definite_rank':first,'ambiguous':ambiguous,'unmapped_ranks':unmapped,'returned':len(candidates)}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--top-k',type=int,default=1000);a=p.parse_args()
 repo=a.repo.resolve();binary=a.binary.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);source=repo/'.gittrace/index.sqlite';qs=[json.loads(x) for x in (HERE/'frozen-v1/questions.jsonl').read_text().splitlines() if json.loads(x)['id'] in MISSES]
 with tempfile.TemporaryDirectory(prefix='fmt-error-ablation-') as tmp:
  zero=Path(tmp)/'zero.sqlite'
  with sqlite3.connect(f'file:{source}?mode=ro',uri=True) as s,sqlite3.connect(zero) as d:s.backup(d)
  with sqlite3.connect(zero) as db:stats=db.execute('select count(*),sum(lineage_depth>0),max(lineage_depth) from chunks').fetchone();db.execute('update chunks set lineage_depth=0')
  result={'index_stats':{'chunks':stats[0],'nonzero_depths':stats[1],'maximum_depth':stats[2]},'top_k':a.top_k,'conditions':{},'method':'normal: seven misses; zero-depth: historical question only. Both rerun without reranking, same binary and CPU environment. Display identities with multiple index IDs are marked ambiguous, not silently disambiguated.'}
  with sqlite3.connect(f'file:{source}?mode=ro',uri=True) as db:
   lookup={}
   for cid,path,start,end,commit in db.execute('select id,filepath,start_line,end_line,commit_sha from chunks'):lookup.setdefault((path,start,end,commit),[]).append(cid)
   occurrences=set(db.execute('select chunk_id,commit_sha,filepath from occurrences'))
   for mode in ('vector','keyword','hybrid'):
    for condition in ('normal','zero_depth'):
     subset=qs if condition=='normal' else [q for q in qs if q['id']=='fmt-12'];stem=mode+'-'+condition;log=out/(stem+'.log');profile=out/(stem+'-profile.json')
     if log.exists() and not profile.exists():raise RuntimeError('Incomplete existing run: '+str(log))
     cmd=[str(binary),'--repo',str(repo),'--index',str(source if condition=='normal' else zero),'--retrieval-mode',mode,'--query-format','instructed','--top-k',str(a.top_k),'--no-laya','--no-interactive','--profile',str(profile)]
     for q in subset:cmd+=['--query',q['question']]
     print(stem,flush=True);start=time.monotonic()
     if not log.exists():
      with log.open('w') as f:proc=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,text=True)
      if proc.returncode:raise RuntimeError(f'{stem} failed ({proc.returncode})')
     prof=json.loads(profile.read_text())
     if not prof['cache_hit'] or prof['chunks_created']!=stats[0]:raise RuntimeError(f'{stem} did not use expected index')
     parsed=b.parse_outputs(log.read_text(),subset);result['conditions'][stem]={'seconds':time.monotonic()-start,'queries':{q['id']:rank_matches(q,parsed[q['id']],lookup,occurrences) for q in subset}}
     (out/'ranks.json').write_text(json.dumps(result,indent=2)+'\n')
 print('Completed rank analysis',flush=True)
if __name__=='__main__':main()
