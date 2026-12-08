#!/usr/bin/env python3
"""Hash expanded evaluation inputs and artifacts; exclude this manifest itself."""
import hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[3]; bench=root/'evaluation/benchmark';out=bench/'results/expanded-v2-artifacts.sha256'
paths=[p for p in (bench/'expanded-v2').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
for d in (bench/'results').glob('expanded-v2-*'):
 if d.is_dir(): paths.extend(p for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
paths.extend([bench/'frozen-v1/questions.jsonl',bench/'frozen-v1/prepare_gittrace_snapshot.sh',bench/'run_benchmark.py',bench/'capture_reranker.py',bench/'prepare_rate_limited_reranker.py',root/'final_report/final_report.md',root/'final_report/final_report_acm.tex',root/'final_report/final_report_acm.pdf'])
paths.extend(p for p in (root/'final_report/expanded_evaluation').rglob('*') if p.is_file())
with out.open('w') as f:
 for p in sorted(set(paths)):
  h=hashlib.sha256()
  with p.open('rb') as stream:
   for block in iter(lambda:stream.read(1048576),b''):h.update(block)
  f.write(f'{h.hexdigest()}  {p.relative_to(root).as_posix()}\n')
print(f'Wrote {len(set(paths))} checksums to {out}')
