#!/usr/bin/env python3
"""Summarize paired embedding-model differences on the GitTrace questions."""
import csv, json, random
from pathlib import Path
from statistics import mean
p=Path(__file__).resolve().parent/'results/frozen-v1-model-ablation'
x=json.loads((p/'metrics.json').read_text())['runs']
a={r['question_id']:r for r in x['jina']['questions']};b={r['question_id']:r for r in x['bge']['questions']}
if a.keys()!=b.keys() or not a: raise ValueError('Model runs do not contain the same questions')
rng=random.Random(20261207);summary={}
for metric in ('precision_at_5','recall_at_5','reciprocal_rank'):
 d=[b[k][metric]-a[k][metric] for k in sorted(a)]
 samples=sorted(mean(rng.choice(d) for _ in d) for _ in range(5000))
 summary[metric]={'jina':mean(a[k][metric] for k in a),'bge':mean(b[k][metric] for k in b),
                  'delta':mean(d),'ci95':[samples[124],samples[4874]],
                  'improved':sum(v>0 for v in d),'same':sum(v==0 for v in d),'worse':sum(v<0 for v in d)}
(p/'paired-comparison.json').write_text(json.dumps({'method':'5000 paired question bootstrap resamples; seed 20261207; GitTrace only','metrics':summary},indent=2)+'\n')
with (p/'per-question.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['model','question','precision_at_5','recall_at_5','reciprocal_rank_at_5'])
 for name,run in x.items():
  for q in run['questions']:w.writerow([name,q['question_id'],q['precision_at_5'],q['recall_at_5'],q['reciprocal_rank']])
print(json.dumps(summary,indent=2))
