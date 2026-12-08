#!/usr/bin/env python3
"""Replay successful Laya candidate pools to another captured reranker."""
import argparse,json,time,urllib.request
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True);p.add_argument('--capture',type=Path,required=True);p.add_argument('--url',required=True);p.add_argument('--target',type=int,default=None,help='Wait until this many pools have been replayed')
a=p.parse_args()
def successes(path):
 return [e for line in path.read_text().splitlines() if line.strip() for e in [json.loads(line)] if e['http_status']==200] if path.exists() else []
completed=successes(a.capture);index=len(completed)
while True:
 source=successes(a.source)
 if len(completed)>len(source): raise SystemExit('More successful replays than source pools')
 for s,e in zip(source,completed):
  if s['request'] != e['request']: raise SystemExit('Existing replay does not match source pool')
 if a.target is not None and index>=a.target: break
 if index>=len(source):
  if a.target is None: break
  time.sleep(3);continue
 request=source[index]['request']; print(f'{index+1}/{a.target or len(source)} {request["query"]}',flush=True)
 body=json.dumps(request).encode()
 for attempt in range(1,4):
  try:
   req=urllib.request.Request(a.url,data=body,headers={'Content-Type':'application/json'})
   with urllib.request.urlopen(req,timeout=240) as response: result=json.load(response)
   ids=[str(x['id']) for x in request['candidates']]; got=[str(x['id']) for x in result['results']]
   if len(ids)!=len(got) or set(ids)!=set(got): raise ValueError('Response candidate IDs do not match request')
   completed=successes(a.capture)
   if len(completed)!=index+1: raise ValueError('Successful capture was not saved')
   index+=1;break
  except Exception as e:
   print(f'attempt {attempt} failed: {type(e).__name__}: {e}',flush=True)
   if attempt==3: raise
   time.sleep(5)
