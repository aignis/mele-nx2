"""Reproduce isolated PoC tooling from immutable Git blobs, without any other worktree.
Run in WSL. This checks tooling/control inputs only; never generates a game corpus/NRO.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',required=True,type=Path,help='clean checkout containing the requested commit')
    p.add_argument('--assets',required=True,type=Path,help='canonical accepted out/ assets, not source scripts')
    p.add_argument('--commit',required=True)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    env=os.environ.copy()
    marker=a.repo/'.git'
    git_config=[]
    if marker.is_file():
        raw=marker.read_text().strip().removeprefix('gitdir: ')
        if re.match(r'^[A-Za-z]:/',raw):
            # Match Git for Windows checkout normalization without changing config.
            git_config=['-c','core.autocrlf=true']
            raw='/mnt/'+raw[0].lower()+raw[2:]
        gd=Path(raw)
        if not gd.is_absolute():gd=a.repo/gd
        common=(gd/(gd/'commondir').read_text().strip()).resolve()
        env.update(GIT_DIR=str(gd),GIT_COMMON_DIR=str(common),GIT_WORK_TREE=str(a.repo))
    def git(*args):return subprocess.check_output(['git',*git_config,'-C',str(a.repo),*args],env=env)
    commit=git('rev-parse',a.commit+'^{commit}').decode().strip()
    if git('rev-parse','HEAD').decode().strip()!=commit:raise ValueError('Checkout must be at requested commit')
    if git('status','--porcelain'):raise ValueError('Checkout is not clean')
    free={str(p):shutil.disk_usage(p).free for p in [Path('/mnt/c'),Path('/mnt/v'),Path('/tmp')]}
    if min(free.values())<40*1024**3:raise ValueError('Less than 40 GiB free')
    a.out.mkdir(parents=True,exist_ok=False);source=a.out/'source';source.mkdir()
    paths=['scripts/t1987','scripts/t2874','scripts/t2879','scripts/t2881']
    data=git('archive',commit,*paths)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(source,filter='data')
    manifest={str(p.relative_to(source)):sha(p) for p in source.rglob('*') if p.is_file()}
    for path,h in manifest.items():
        blob=git('show',commit+':'+path)
        if hashlib.sha256(blob).hexdigest()!=h:raise ValueError('Source/blob mismatch: '+path)
    result=dict(task='T2881',commit=commit,clean_checkout=True,source_export=str(source),
                source_sha256=manifest,free_bytes=free,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],status='RUNNING')
    receipt=a.out/'receipt.json'
    def save():receipt.write_text(json.dumps(result,indent=2)+'\n')
    save()
    def run(label,argv):
        log=a.out/(label+'.log')
        with log.open('w') as f:proc=subprocess.run(argv,cwd=source,stdout=f,stderr=subprocess.STDOUT)
        result['commands'].append(dict(label=label,argv=argv,returncode=proc.returncode,log_sha256=sha(log)));save()
        if proc.returncode:raise ValueError(label+' failed; see '+str(log))
    py=sys.executable
    run('plan-gates',[py,'-m','unittest','discover','-s','scripts/t2874','-p','test_pipeline.py'])
    run('native-archive-gates',[py,str(source/'scripts/t2879/test_guard.py')])
    run('inventory',[py,str(source/'scripts/t2874/pipeline.py'),'inventory','--repo',str(a.assets),'--out',str(a.out/'inventory.json')])
    run('baseline',[py,str(source/'scripts/t2879/guard.py'),'baseline','--inventory',str(a.out/'inventory.json'),'--out',str(a.out/'baseline.json')])
    # CLI/import smoke tests run the actual auditor entrypoint from the exported tree.
    run('audit-cli',[py,str(source/'scripts/t2879/audit.py'),'--help'])
    for path,h in manifest.items():
        if sha(source/path)!=h:raise ValueError('Source changed during checks: '+path)
    result.update(status='ISOLATED_TOOLING_PASS_CPP_CANDIDATE_PENDING',finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts={name:sha(a.out/name) for name in ['inventory.json','baseline.json']},limits=['No candidate ELF/map delivered; candidate audit remains pending','No whole-program semantic proof','Accepted runtime/archive provenance remains inherited by hash','No emitter changes, game regeneration, NRO, Thor or FTP'])
    save();print(result['status']);print(str(receipt))
if __name__=='__main__':main()
