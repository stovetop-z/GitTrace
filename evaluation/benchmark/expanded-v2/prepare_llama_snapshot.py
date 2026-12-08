#!/usr/bin/env python3
"""Construct a deterministic, question-independent source snapshot."""
import argparse, hashlib, json, subprocess, tarfile, io
from pathlib import Path

REV = 'a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44'
ROOTS = ('src/', 'common/', 'tools/server/')
SUFFIXES = ('.c', '.cpp', '.h', '.hpp')
IGNORE = 'docs/\ntests/\nmodels/\n*.md\n*.txt\n*.csv\n*.json\n*.jsonl\n*.yaml\n*.yml\n'

def git(repo, *args, **kwargs):
    return subprocess.check_output(['git', '-C', str(repo), *args], **kwargs)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('destination', type=Path)
    p.add_argument('--manifest', type=Path, required=True)
    a=p.parse_args(); source=a.source.resolve(); dest=a.destination.resolve()
    if dest.exists(): raise SystemExit(f'Destination already exists: {dest}')
    names=git(source,'ls-tree','-r','--name-only',REV).decode().splitlines()
    paths=sorted(x for x in names if x.startswith(ROOTS) and x.endswith(SUFFIXES))
    if not paths: raise SystemExit('No matching source files')
    archive=git(source,'archive',REV,'--',*paths)
    dest.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter='data')
    (dest/'.gittraceignore').write_text(IGNORE)
    subprocess.run(['git','init','-q',str(dest)],check=True)
    subprocess.run(['git','-C',str(dest),'add','-A'],check=True)
    import os
    env=os.environ.copy(); env.update(GIT_AUTHOR_NAME='GitTrace Benchmark',GIT_AUTHOR_EMAIL='benchmark@example.invalid',GIT_COMMITTER_NAME='GitTrace Benchmark',GIT_COMMITTER_EMAIL='benchmark@example.invalid',GIT_AUTHOR_DATE='2026-01-01T00:00:00Z',GIT_COMMITTER_DATE='2026-01-01T00:00:00Z')
    subprocess.run(['git','-C',str(dest),'-c','core.hooksPath=/dev/null','commit','-q','-m','Expanded llama.cpp source benchmark'],env=env,check=True)
    files=[{'path':x,'sha256':hashlib.sha256((dest/x).read_bytes()).hexdigest()} for x in paths]
    manifest={'upstream_revision':REV,'rule':{'roots':ROOTS,'suffixes':SUFFIXES,'history':'single synthetic commit'},'snapshot_commit':git(dest,'rev-parse','HEAD').decode().strip(),'snapshot_tree':git(dest,'rev-parse','HEAD^{tree}').decode().strip(),'files':files}
    a.manifest.parent.mkdir(parents=True,exist_ok=True); a.manifest.write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'{len(files)} files; snapshot {manifest["snapshot_commit"]}')
if __name__=='__main__': main()
