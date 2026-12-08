#!/usr/bin/env python3
"""Record SHA-256 checksums for the preserved report inputs and outputs."""
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'evaluation/benchmark'
paths=[]
for dirname in ('frozen-v1',):
 paths.extend(p for p in (BASE/dirname).rglob('*') if p.is_file())
for p in (BASE/'results').glob('frozen-v1-*'):
 if p.is_dir(): paths.extend(x for x in p.rglob('*') if x.is_file())
paths.append(BASE/'results/candidate-judgment-comparison.json')
paths.extend((BASE/'judgments').glob('*-all-modes.json'))
paths.extend([BASE/'judgments/gt01-vector-pilot.json',BASE/'judgments/codex-review.json'])
for name in ('run_benchmark.py','run_ablations.py','run_model_ablation.py','analyze_ablations.py',
             'analyze_model_ablation.py','compare_cpp_models.py','compare_candidate_judgments.py','compare_known_labels.py',
             'capture_reranker.py','prepare_rate_limited_reranker.py','review_candidates.py',
             'test_scoring.py','test_model_runner.py','verify_report_results.py','build_final_report.py','write_artifact_manifest.py',
             'labeling-audit.md','question-review.md','reranker-reproduction.md'):
 paths.append(BASE/name)
paths.extend(p for p in (ROOT/'final_report').iterdir() if p.is_file())
paths.extend([BASE/'README.md',BASE.parent/'README.md',BASE.parent/'professor-feedback-checklist.md'])
paths.extend([ROOT/'CMakeLists.txt',ROOT/'main.cc',ROOT/'laya_service.py',
              ROOT/'requirements-laya.txt',ROOT/'requirements-gemini.txt',ROOT/'GitTrace/rsc/grammar.txt'])
# The pre-existing local retrieval.cpp edit is outside this artifact set.
paths.extend(p for p in (ROOT/'GitTrace').rglob('*') if p.is_file() and p.suffix in ('.cpp','.h')
             and 'grammars' not in p.parts and p != ROOT/'GitTrace/chunkdb/retrieval.cpp')
paths=sorted(set(paths))
out=BASE/'results/frozen-v1-artifacts.sha256'
with out.open('w') as stream:
 for path in paths:
  h=hashlib.sha256()
  with path.open('rb') as f:
   for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
  stream.write(f'{h.hexdigest()}  {path.relative_to(ROOT).as_posix()}\n')
print(f'Wrote {len(paths)} checksums to {out.relative_to(ROOT)}')
