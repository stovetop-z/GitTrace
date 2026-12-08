#!/usr/bin/env python3
"""Checksum the frozen fmt test, artifacts and reports."""
import hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[3];bench=root/'evaluation/benchmark';p=bench/'heldout-fmt';out=bench/'results/fmt-heldout-v1-artifacts.sha256'
paths=[x for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts]
paths += [x for x in (bench/'results/fmt-heldout-v1').rglob('*') if x.is_file()]
paths += [bench/'capture_reranker.py',bench/'expanded-v2/replay_pools.py',bench/'run_benchmark.py',root/'final_report/FmtHeldoutResults.md',root/'final_report/final_report.md',root/'final_report/final_report_acm.tex',root/'final_report/final_report_acm.pdf']
with out.open('w') as f:
 for path in sorted(set(paths)):
  h=hashlib.sha256()
  with path.open('rb') as stream:
   for b in iter(lambda:stream.read(1048576),b''):h.update(b)
  f.write(f'{h.hexdigest()}  {path.relative_to(root).as_posix()}\n')
print(f'Wrote {len(set(paths))} checksums to {out}')
