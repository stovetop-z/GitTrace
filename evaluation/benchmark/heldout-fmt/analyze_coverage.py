#!/usr/bin/env python3
"""Summarize span coverage and repeated candidate text from saved artifacts."""
import argparse,collections,json,sqlite3
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();db=sqlite3.connect(f'file:{a.index.resolve()}?mode=ro',uri=True)
qs=[json.loads(x) for x in (HERE/'frozen-v1/questions.jsonl').read_text().splitlines()];events=[json.loads(x) for x in a.capture.read_text().splitlines() if x.strip() and json.loads(x)['http_status']==200]
if len(events)!=36:raise ValueError('Expected 36 pools')
coverage=[]
for q in qs:
 for unit in q['units']:
  for s in unit['spans']:
   chunks=db.execute('select distinct c.start_line,c.end_line from chunks c join occurrences o on o.chunk_id=c.id where c.filepath=? and o.filepath=? and o.commit_sha=? and c.start_line<=? and c.end_line>=?',(s['path'],s['path'],s['commit'],s['end_line'],s['start_line'])).fetchall()
   missing=[n for n in range(s['start_line'],s['end_line']+1) if not any(x<=n<=y for x,y in chunks)]
   coverage.append({'question_id':q['id'],'unit':unit['id'],'span':s,'overlapping_ranges':chunks,'single_chunk_covers_span':any(x<=s['start_line'] and y>=s['end_line'] for x,y in chunks),'uncovered_line_numbers':missing})
miss={'fmt-01','fmt-02','fmt-03','fmt-06','fmt-07','fmt-10','fmt-12'};duplicates=[]
for i,e in enumerate(events):
 q=qs[i%12]
 if q['id'] not in miss:continue
 c=e['request']['candidates'];counts=collections.Counter((x['path'],x['text']) for x in c)
 duplicates.append({'mode':('vector','keyword','hybrid')[i//12],'question_id':q['id'],'candidate_count':len(c),'duplicate_slots':len(c)-len(counts),'largest_group':max(counts.values())})
syntax=dict(db.execute('select syntax_type,count(*) from chunks group by syntax_type'));out={'coverage':coverage,'duplicate_summary':duplicates,'syntax_counts':syntax,'definition':'Duplicate slot is a repeated exact (path, captured text) within the same top-ten pool; commits and IDs may differ. Historical revisions may matter and are not automatically interchangeable.'};a.output.write_text(json.dumps(out,indent=2)+'\n');print('Wrote',len(coverage),'span checks and',len(duplicates),'pool summaries')
