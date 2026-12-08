#!/usr/bin/env python3
"""Run matched, no-reranker ablations on copies of existing frozen indexes."""
import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path
from run_benchmark import load_questions, parse_outputs, score_question, aggregate

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {'gittrace': '55aa19664c71ab3f481ad680e4e4a0d255b9c7a6',
            'llama_cpp': '36724776ba535fea35412a51b8441287c8c31725'}
CONDITIONS = [('vector', False, False, 'instructed'), ('keyword', False, False, 'instructed'),
              ('hybrid', False, False, 'instructed'), ('keyword', True, False, 'instructed'),
              ('hybrid', True, False, 'instructed'), ('vector', False, True, 'instructed'),
              ('hybrid', False, True, 'instructed'), ('vector', False, False, 'raw')]

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--gittrace-snapshot', type=Path, required=True)
    p.add_argument('--llama-snapshot', type=Path, required=True)
    p.add_argument('--binary', type=Path, default=ROOT/'build-release/GitTrace')
    p.add_argument('--output', type=Path, required=True)
    args=p.parse_args()
    repositories={'gittrace':args.gittrace_snapshot.resolve(),'llama_cpp':args.llama_snapshot.resolve()}
    binary=args.binary.resolve(); output=args.output.resolve(); output.mkdir(parents=True,exist_ok=True)
    qs=load_questions(); runs={}; index_stats={}
    with tempfile.TemporaryDirectory(prefix='gittrace-ablation-') as tmp:
        for name,repo in repositories.items():
            head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
            if head != EXPECTED[name]: raise RuntimeError(f'Unexpected snapshot for {name}: {head}')
            source=repo/'.gittrace/index.sqlite'
            if not source.exists(): raise RuntimeError(f'Missing warm index: {source}')
            base=Path(tmp)/(name+'-base.sqlite'); zero=Path(tmp)/(name+'-zero.sqlite')
            # SQLite backup includes committed WAL contents and avoids modifying the source index.
            with sqlite3.connect(f'file:{source}?mode=ro', uri=True) as src, sqlite3.connect(base) as dst:
                src.backup(dst)
            shutil.copyfile(base,zero)
            with sqlite3.connect(zero) as db:
                count, older, depth = db.execute('SELECT count(*),sum(lineage_depth > 0),max(lineage_depth) FROM chunks').fetchone()
                db.execute('UPDATE chunks SET lineage_depth=0')
            index_stats[name]={'chunks':count,'chunks_with_nonzero_depth':older,'max_depth':depth,'source_index_sha256':sha(source)}
            subset=[q for q in qs if q['repo']==name]
            for mode,expand,no_decay,query_format in CONDITIONS:
                label=f'{mode}-{ "expanded" if expand else "base" }-{ "zero-depth" if no_decay else "normal-depth" }-{query_format}'
                stem=name+'-'+label; log=output/(stem+'.log'); profile=output/(stem+'-profile.json')
                cmd=[str(binary),'--repo',str(repo),'--index',str(zero if no_decay else base),
                     '--retrieval-mode',mode,'--query-format',query_format,'--top-k','10',
                     '--no-laya','--no-interactive','--profile',str(profile)]
                if expand: cmd.append('--query-expansion')
                for q in subset: cmd.extend(['--query',q['question']])
                print('Running',stem,flush=True)
                process=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
                log.write_text(process.stdout)
                if process.returncode: raise RuntimeError(f'{stem} failed; see {log}')
                prof=json.loads(profile.read_text())
                if not prof['cache_hit'] or prof['chunks_created'] != count:
                    raise RuntimeError(f'{stem} did not reuse the expected index; see {profile}')
                parsed=parse_outputs(process.stdout,subset)
                rows=[score_question(q,parsed[q['id']],head,repo) for q in subset]
                runs[stem]={'repo':name,'mode':mode,'expansion':expand,'zero_depth':no_decay,
                            'query_format':query_format,'log':log.name,'profile':profile.name,
                            'questions':rows,'aggregate':aggregate(rows)}
    model=ROOT/'GitTrace/chunkdb/embedder/jina-embeddings-v2-base-code-Q4_K_M.gguf'
    result={'binary_sha256':sha(binary),'model_sha256':sha(model),'index_stats':index_stats,'runs':runs,
            'conditions':{'top_k_retrieved':10,'top_k_scored':5,'reranker':False,
                          'zero_depth':'Copy of cache with lineage_depth set to zero; embeddings unchanged.'}}
    (output/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Wrote',output/'metrics.json',flush=True)

if __name__=='__main__': main()
