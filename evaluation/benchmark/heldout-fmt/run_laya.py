#!/usr/bin/env python3
"""Capture fmt top-ten pools and Laya outputs without scoring fallback responses."""
import argparse,json,re,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--url',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
 qs=[json.loads(x) for x in (HERE/'frozen-v1/questions.jsonl').read_text().splitlines()]
 for mode in ('vector','keyword','hybrid'):
  for q in qs:
   for attempt in range(1,4):
    stem=f'{mode}-{q["id"]}-attempt-{attempt}';log=out/(stem+'.log');profile=out/(stem+'-profile.json')
    if log.exists():raise RuntimeError(f'Refusing to overwrite {log}')
    cmd=[str(args.binary.resolve()),'--repo',str(args.repo.resolve()),'--retrieval-mode',mode,'--query-format','instructed','--top-k','5','--no-interactive','--profile',str(profile),'--laya-url',args.url,'--query',q['question']]
    print(stem,flush=True);t=time.monotonic();p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log.write_text(p.stdout);success=p.returncode==0 and bool(re.search(r'^Reranker accepted \d+/\d+ candidates as relevant\.$',p.stdout,re.M));print(f'exit={p.returncode} success={success} seconds={time.monotonic()-t:.1f}',flush=True)
    if success:break
    with (out/'failures.jsonl').open('a') as f:f.write(json.dumps({'mode':mode,'question':q['id'],'attempt':attempt,'returncode':p.returncode,'log':log.name})+'\n')
    if attempt==3:raise RuntimeError(f'Failed after retries: {mode}/{q["id"]}')
    time.sleep(3)
if __name__=='__main__':main()
