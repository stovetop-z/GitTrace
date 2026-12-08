#!/usr/bin/env python3
"""Record independent question review without revealing proposed evidence."""
import argparse, datetime, hashlib, json, os, subprocess, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS=HERE/'questions-draft.jsonl'
HEAD='40626af88bd7df9a5fb80be7b25ac85b122d6c21'

def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf-8') as f:
  tmp=f.name;json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n')
 os.replace(tmp,path)

def validate_span(repo,path,start,end,revision):
 try:
  start,end=int(start),int(end)
  if start<1 or end<start: raise ValueError('invalid range')
  revision=subprocess.check_output(['git','-C',str(repo),'rev-parse','--verify',revision+'^{commit}'],text=True,stderr=subprocess.DEVNULL).strip()
  content=subprocess.check_output(['git','-C',str(repo),'show',revision+':'+path],stderr=subprocess.DEVNULL)
  if end>len(content.splitlines()): raise ValueError('end line exceeds file length')
  return {'path':path,'start_line':start,'end_line':end,'commit':revision}
 except (ValueError,subprocess.CalledProcessError) as e: raise ValueError(f'Invalid evidence: {e}')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--reviewer',required=True)
 a=p.parse_args();repo=a.repo.resolve();qs=[json.loads(x) for x in QUESTIONS.read_text().splitlines() if x.strip()];digest=hashlib.sha256(QUESTIONS.read_bytes()).hexdigest()
 head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
 if head!=HEAD: raise SystemExit('Wrong checkout revision; see README.')
 if a.output.exists():
  data=json.loads(a.output.read_text())
  if data['questions_sha256']!=digest or data['reviewer']!=a.reviewer: raise SystemExit('Output belongs to different questions or reviewer.')
 else:data={'reviewer':a.reviewer,'questions_sha256':digest,'repo_head':head,'reviews':{}}
 print('Review questions without consulting proposed-evidence.jsonl or model outputs. Inspect the source checkout separately.')
 print('Choose accept, revise, reject, or skip. For accepted/revised questions provide your own evidence spans.')
 for q in qs:
  if q['id'] in data['reviews']:continue
  print(f"\n{q['id']} ({q['kind']}): {q['question']}")
  while True:
   status=input('Verdict [a=accept, r=revise, x=reject, s=skip, q=quit]: ').strip().lower()
   if status in ('a','r','x','s','q'):break
  if status=='q': break
  if status=='s':continue
  revised=input('Revised question: ').strip() if status=='r' else ''
  if status=='r' and not revised: print('No revision supplied; skipped.');continue
  spans=[]
  if status in ('a','r'):
   print('Provide independently identified path, inclusive start/end lines and commit. Empty path finishes.')
   while True:
    path=input('Path: ').strip()
    if not path:break
    start=input('Start line: ').strip();end=input('End line: ').strip();revision=input(f'Commit [default {HEAD[:12]}]: ').strip() or HEAD
    try: spans.append(validate_span(repo,path,start,end,revision))
    except ValueError as e:print(e)
   if not spans:print('No evidence supplied; skipped.');continue
  notes=input('Reason or caveats: ').strip()
  data['reviews'][q['id']]={'verdict':{'a':'accept','r':'revise','x':'reject'}[status],'revised_question':revised or None,'evidence':spans,'notes':notes,'reviewed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
  save(a.output,data)
 print(f"Saved {len(data['reviews'])}/{len(qs)} reviews to {a.output}")
if __name__=='__main__':main()
