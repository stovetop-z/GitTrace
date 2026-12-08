#!/usr/bin/env python3
"""Run captured reranking for one repo; never count a failed fallback as a result."""
import argparse, json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run_benchmark as b

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for flag in ('repo-name','snapshot','binary','url','output'): p.add_argument('--'+flag,required=True)
 a=p.parse_args(); out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 repo=Path(a.snapshot).resolve(); questions=[q for q in b.load_questions() if q['repo']==a.repo_name]; assert questions
 sha=b.head_sha(repo); runs={}
 for mode in b.MODES:
  rows=[]
  for q in questions:
   for attempt in range(1,4):
    stem=f'{a.repo_name}-{mode}-{q["id"]}-attempt-{attempt}'
    command=[str(Path(a.binary).resolve()),'--repo',str(repo),'--retrieval-mode',mode,'--query-format','instructed','--top-k','5','--no-interactive','--profile',str(out/(stem+'-profile.json')),'--laya-url',a.url,'--query',q['question']]
    log=out/(stem+'.log'); print(stem,flush=True)
    try:
     text=b.run_cli(command,log,stem)
     section=b.query_sections(text).get(q['question'],'')
     if b.reranker_failed(section): raise RuntimeError('Reranker failed or fell back')
     parsed=b.parse_outputs(text,[q]); rows.append(b.score_question(q,parsed[q['id']],sha,repo));break
    except (RuntimeError,OSError,subprocess.CalledProcessError) as e:
     with (out/'failures.jsonl').open('a') as f: f.write(json.dumps({'stem':stem,'error':str(e)})+'\n')
     if attempt==3: raise
     time.sleep(3)
  runs[mode]={'questions':rows,'aggregate':b.aggregate(rows)}
  (out/(a.repo_name+'-partial.json')).write_text(json.dumps({'repo':a.repo_name,'snapshot':sha,'runs':runs},indent=2)+'\n')
 (out/(a.repo_name+'-metrics.json')).write_text(json.dumps({'repo':a.repo_name,'snapshot':sha,'runs':runs},indent=2)+'\n')
if __name__=='__main__': main()
