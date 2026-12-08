#!/usr/bin/env python3
"""Score captured fmt candidates against occurrence-aware evidence units."""
import sqlite3
from pathlib import Path

class Index:
 def __init__(self,path):
  self.db=sqlite3.connect(f'file:{Path(path).resolve()}?mode=ro',uri=True)
 def close(self): self.db.close()
 def validate_candidate(self,c):
  row=self.db.execute('select filepath,start_line,end_line,commit_sha from chunks where id=?',(int(c['id']),)).fetchone()
  expected=(c['path'],c['start_line'],c['end_line'],c['commit_sha'])
  if row!=expected: raise ValueError(f'Candidate {c["id"]} does not match the frozen index: {row} != {expected}')
 def has_occurrence(self,c,revision,path):
  return self.db.execute('select 1 from occurrences where chunk_id=? and commit_sha=? and filepath=? limit 1',(int(c['id']),revision,path)).fetchone() is not None

def score(question,candidates,index):
 ids=[str(c['id']) for c in candidates]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate candidate IDs')
 for c in candidates:index.validate_candidate(c)
 covered=set();first=None;results=[]
 for rank,c in enumerate(candidates[:5],1):
  hits=[]
  for unit in question['units']:
   for span in unit['spans']:
    if (c['path']==span['path'] and c['start_line']<=span['end_line'] and c['end_line']>=span['start_line'] and index.has_occurrence(c,span['commit'],span['path'])):
     hits.append(unit['id']);covered.add(unit['id']);break
  if hits and first is None:first=rank
  results.append({'rank':rank,'id':str(c['id']),'matched_units':hits})
 count=len(question['units'])
 if not count:raise ValueError('Question has no evidence units')
 return {'question_id':question['id'],'kind':question['kind'],'precision_at_5':sum(bool(r['matched_units']) for r in results)/5,'recall_at_5':len(covered)/count,'reciprocal_rank':1/first if first else 0.0,'first_relevant_rank':first,'covered_units':sorted(covered),'historical_complete_at_5':len(covered)==count if question['kind']=='history' else None,'retrieved':results}
