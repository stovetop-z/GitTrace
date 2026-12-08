#!/usr/bin/env python3
"""Create paired, repository-stratified summaries of frozen benchmark runs."""
import csv, json, random
from pathlib import Path
from statistics import mean
BASE=Path(__file__).resolve().parent
abl=json.loads((BASE/'results/frozen-v1-ablations/metrics.json').read_text())['runs']
laya=json.loads((BASE/'results/frozen-v1-laya/metrics.json').read_text())['runs']
gemini=json.loads((BASE/'results/frozen-v1-gemini/metrics.json').read_text())['runs']
METRICS=('precision_at_5','recall_at_5','reciprocal_rank')
def rows(source, suffix):
 return {r['question_id']:r for key,v in source.items() if key.endswith(suffix) for r in v['questions']}
def ab(mode,expanded=False,zero=False,fmt='instructed'):
 return rows(abl, f'{mode}-{"expanded" if expanded else "base"}-{"zero-depth" if zero else "normal-depth"}-{fmt}')
def rr(source, mode, state):return rows(source,f'/{mode}/{state}')
comparisons=[]
for mode in ('keyword','hybrid'):
 comparisons.append((f'{mode}: expansion on - off',ab(mode,True),ab(mode)))
for mode in ('vector','hybrid'):
 comparisons.append((f'{mode}: zero depth - normal depth',ab(mode,zero=True),ab(mode)))
comparisons.append(('vector: raw query - instructed query',ab('vector',fmt='raw'),ab('vector')))
comparisons += [('keyword - vector',ab('keyword'),ab('vector')),('hybrid - keyword',ab('hybrid'),ab('keyword'))]
for mode in ('vector','keyword','hybrid'):
 for name,source in [('Laya',laya),('Gemini',gemini)]:
  comparisons.append((f'{mode}: {name} - no reranker',rr(source,mode,'rerank'),rr(source,mode,'no_rerank')))
rng=random.Random(20261207)
summaries=[];question_rows=[]
for name,treatment,baseline in comparisons:
 if set(treatment)!=set(baseline):raise ValueError(f'Unpaired questions: {name}')
 ids=sorted(treatment)
 for metric in METRICS:
  diffs={i:treatment[i][metric]-baseline[i][metric] for i in ids}
  groups=[[i for i in ids if treatment[i]['repo']==repo] for repo in ('gittrace','llama_cpp')]
  samples=[]
  for _ in range(5000):
   sample=[rng.choice(g) for g in groups for _ in g if g]
   samples.append(mean(diffs[i] for i in sample))
  samples.sort(); vals=list(diffs.values())
  summaries.append({'comparison':name,'metric':metric,'n':len(ids),'baseline':mean(baseline[i][metric] for i in ids),
                    'treatment':mean(treatment[i][metric] for i in ids),'delta':mean(vals),
                    'bootstrap_low':samples[124],'bootstrap_high':samples[4874],
                    'improved':sum(x>1e-9 for x in vals),'unchanged':sum(abs(x)<=1e-9 for x in vals),'worse':sum(x < -1e-9 for x in vals)})
  for i in ids:question_rows.append({'comparison':name,'metric':metric,'question_id':i,'repo':treatment[i]['repo'],
                                    'baseline':baseline[i][metric],'treatment':treatment[i][metric],'delta':diffs[i]})
out=BASE/'results/frozen-v1-ablations'
(out/'paired-analysis.json').write_text(json.dumps({'bootstrap':'5000 paired question resamples, stratified by repository; 2.5th and 97.5th percentiles; seed 20261207','summaries':summaries,'per_question':question_rows},indent=2)+'\n')
with (out/'paired-per-question.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=question_rows[0].keys());w.writeheader();w.writerows(question_rows)
for r in summaries:
 if r['metric']=='reciprocal_rank':print(f"{r['comparison']}: {r['baseline']:.3f} -> {r['treatment']:.3f}, delta {r['delta']:+.3f}, CI [{r['bootstrap_low']:+.3f}, {r['bootstrap_high']:+.3f}], W/T/L {r['improved']}/{r['unchanged']}/{r['worse']}")
