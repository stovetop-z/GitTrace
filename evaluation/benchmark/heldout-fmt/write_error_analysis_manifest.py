#!/usr/bin/env python3
"""Checksum fmt diagnostic scripts, inputs, outputs and reports."""
import hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[3];bench=root/'evaluation/benchmark';held=bench/'heldout-fmt';result=bench/'results/fmt-error-analysis-v1';out=bench/'results/fmt-error-analysis-v1-artifacts.sha256'
paths=[x for x in result.rglob('*') if x.is_file()]
paths += [held/x for x in ['analyze_misses.py','analyze_coverage.py','content_sensitivity.py','write_error_analysis_manifest.py','score.py','frozen-v1/questions.jsonl','frozen-v1/config.json','frozen-v1/SHA256SUMS']]
paths += [bench/'run_benchmark.py',bench/'results/fmt-heldout-v1/laya/exchanges.jsonl',bench/'results/fmt-heldout-v1/gemini/exchanges.jsonl',bench/'results/fmt-heldout-v1/index.sqlite.gz',root/'final_report/FmtErrorAnalysis.md',root/'final_report/FmtHeldoutResults.md',root/'final_report/final_report.md',root/'final_report/final_report_acm.tex',root/'final_report/final_report_acm.pdf']
with out.open('w') as f:
 for p in sorted(set(paths)):
  h=hashlib.sha256()
  with p.open('rb') as s:
   for block in iter(lambda:s.read(1048576),b''):h.update(block)
  f.write(f'{h.hexdigest()}  {p.relative_to(root).as_posix()}\n')
print(f'Wrote {len(set(paths))} checksums to {out}')
