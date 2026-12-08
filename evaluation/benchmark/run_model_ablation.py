#!/usr/bin/env python3
"""Cold-index two local embedding models on the frozen GitTrace snapshot."""
import argparse, hashlib, json, sqlite3, subprocess, tempfile, time
from pathlib import Path
from run_benchmark import load_questions,parse_outputs,score_question,aggregate
ROOT=Path(__file__).resolve().parents[2]
REV='55aa19664c71ab3f481ad680e4e4a0d255b9c7a6'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--binary',type=Path,default=ROOT/'build-release/GitTrace');args=p.parse_args()
 repo=args.snapshot.resolve();binary=args.binary.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
 head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
 if head!=REV:raise RuntimeError(f'Unexpected snapshot {head}')
 models={'jina':ROOT/'GitTrace/chunkdb/embedder/jina-embeddings-v2-base-code-Q4_K_M.gguf','bge':ROOT/'GitTrace/chunkdb/embedder/bge-code-v1-q8_0.gguf'}
 qs=[q for q in load_questions() if q['repo']=='gittrace'];runs={}; index_metadata={}
 with tempfile.TemporaryDirectory(prefix='gittrace-model-ablation-') as tmp:
  for name,model in models.items():
   log=out/(name+'.log');profile=out/(name+'-profile.json');index=Path(tmp)/(name+'.sqlite')
   cmd=[str(binary),'--repo',str(repo),'--index',str(index),'--embedding-model',str(model),'--rebuild-index','--retrieval-mode','vector','--query-format','instructed','--top-k','10','--no-laya','--no-interactive','--profile',str(profile)]
   for q in qs:cmd.extend(['--query',q['question']])
   dev_log=ROOT/'dev.log'
   log_offset=dev_log.stat().st_size if dev_log.exists() else 0
   print('Running',name,flush=True);start=time.monotonic()
   proc=subprocess.Popen(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
   parts=[]
   with log.open('w') as f:
    for line in proc.stdout:
     f.write(line);parts.append(line)
     if line.startswith(('Embedding:','Embedding complete:')):print(line.strip(),flush=True)
   code=proc.wait(); elapsed=time.monotonic()-start
   if code:raise RuntimeError(f'{name} failed ({code}); see {log}')
   if dev_log.exists():
    with dev_log.open('r',encoding='utf-8',errors='replace') as stream:
     stream.seek(log_offset)
     evidence=[line for line in stream if any(s in line for s in ('layers to GPU','failed to create command queue','Loaded embedding model with CPU backend'))]
    (out/(name+'-backend-log.txt')).write_text(''.join(evidence))
   prof=json.loads(profile.read_text())
   if prof['cache_hit'] or prof['embedding_failures']:raise RuntimeError(f'{name} did not complete a valid cold index')
   with sqlite3.connect(f'file:{index}?mode=ro',uri=True) as db:
    chunk_rows=db.execute('select filepath,commit_sha,start_line,end_line,syntax_type,syntax_ordinal,input from chunks order by filepath,commit_sha,start_line,end_line,syntax_type,syntax_ordinal,input').fetchall()
    count,nonzero,max_depth=db.execute('select count(*),sum(lineage_depth>0),max(lineage_depth) from chunks').fetchone()
   index_metadata[name]={'chunks':count,'nonzero_depth':nonzero,'max_depth':max_depth,
     'chunk_metadata_sha256':hashlib.sha256(json.dumps(chunk_rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()}
   (out/'index-metadata.json').write_text(json.dumps(index_metadata,indent=2)+'\n')
   parsed=parse_outputs(''.join(parts),qs);rows=[score_question(q,parsed[q['id']],head,repo) for q in qs]
   runs[name]={'model':model.name,'model_sha256':sha(model),'profile':prof,'wall_seconds':elapsed,'aggregate':aggregate(rows),'questions':rows,'log':log.name}
   (out/'metrics.partial.json').write_text(json.dumps(runs,indent=2)+'\n')
 if runs['jina']['profile']['chunks_created']!=runs['bge']['profile']['chunks_created']:raise RuntimeError('Models produced different chunk counts')
 if index_metadata['jina']['chunk_metadata_sha256']!=index_metadata['bge']['chunk_metadata_sha256']:raise RuntimeError('Models produced different chunks')
 (out/'metrics.json').write_text(json.dumps({'snapshot':head,'binary_sha256':sha(binary),'runs':runs},indent=2)+'\n')
 print('Completed model comparison',flush=True)
if __name__=='__main__':main()
