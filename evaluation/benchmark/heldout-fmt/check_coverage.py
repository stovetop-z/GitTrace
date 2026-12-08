#!/usr/bin/env python3
"""Check all frozen source spans and units against index occurrences."""
import argparse,json,sqlite3
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();db=sqlite3.connect(f'file:{a.index.resolve()}?mode=ro',uri=True)
questions=[json.loads(x) for x in (HERE/'frozen-v1/questions.jsonl').read_text().splitlines()];rows=[]
for q in questions:
 for unit in q['units']:
  for s in unit['spans']:
   n=db.execute('select count(distinct c.id) from chunks c join occurrences o on o.chunk_id=c.id where c.filepath=? and o.filepath=? and o.commit_sha=? and c.start_line<=? and c.end_line>=?',(s['path'],s['path'],s['commit'],s['end_line'],s['start_line'])).fetchone()[0]
   rows.append({'question_id':q['id'],'unit':unit['id'],'span':s,'overlapping_chunks':n})
missing=[r for r in rows if not r['overlapping_chunks']]; units={(r['question_id'],r['unit']) for r in rows};missing_units=[list(u) for u in sorted(units) if not any(r['overlapping_chunks'] and (r['question_id'],r['unit'])==u for r in rows)]
output={'spans':rows,'total_spans':len(rows),'uncovered_spans':len(missing),'total_units':len(units),'uncovered_units':missing_units,'note':'Overlap and occurrence do not prove that a chunk contains the entire span or a complete answer.'};a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(output,indent=2)+'\n');print(f'{len(rows)-len(missing)}/{len(rows)} spans and {len(units)-len(missing_units)}/{len(units)} units have overlapping indexed chunks')
if missing_units:raise SystemExit(1)
