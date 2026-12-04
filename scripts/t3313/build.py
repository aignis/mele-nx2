#!/usr/bin/env python3
"""Rebuild only T3301 session object with exact integration headers with existing accredited recipes."""
import hashlib,io,json,pathlib,subprocess,tarfile,sys
repo=pathlib.Path('/mnt/v/masseffect/me1-sw2');out=repo/'out/t3313';out.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','5bb08d0a'],text=True).strip()
tmp=pathlib.Path('/tmp/me1-build/t3313');src=tmp/'source';src.mkdir(parents=True,exist_ok=True)
data=subprocess.check_output(['git','-C',str(repo),'archive',commit,'runtime'])
with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(src,filter='data')
wrapper=src/'compile_with_receipt.py'
wrapper.write_bytes(subprocess.check_output(['git','-C',str(repo),'show',commit+':scripts/t1987/compile_with_receipt.py']))
items=[]
for name,recipe,old in [('lift_session','t3280','/tmp/me1-build/t3280')]:
 r=json.loads((repo/f'out/{recipe}/{name}.o.receipt.json').read_text());obj=tmp/f'{name}.o';dep=tmp/f'{name}.o.d';receipt=out/f'{name}.o.receipt.json'
 cmd=[x.replace(old+'/source',str(src)) for x in r['command']]
 cmd[cmd.index('-MF')+1]=str(dep);cmd[cmd.index('-o')+1]=str(obj)
 # The old terminal recipe has an extra objects/ directory; -o above is authoritative.
 source=src/f'runtime/switch/source/{name}.c'
 args=[sys.executable,str(wrapper),'--object',str(obj),'--output-receipt',str(receipt),'--source-repo',str(repo),'--source-commit',commit,'--source',f'runtime/switch/source/{name}.c={source}','--depfile',str(dep),'--depfile-repo-root',str(src),'--',*cmd]
 (out/f'{name}.command.json').write_text(json.dumps(args,indent=2)+'\n')
 with (out/f'{name}.log').open('w') as log:subprocess.run(args,cwd=repo,stdout=log,stderr=subprocess.STDOUT,check=True)
 final=out/obj.name;final.write_bytes(obj.read_bytes());r=json.loads(receipt.read_text())
 assert r['compile_returncode']==0
 for entry in r['sources']+r['headers']:
  assert entry['git_blob_sha256']==entry['sha256_before']==entry['sha256_after'],entry
 sha=hashlib.sha256(final.read_bytes()).hexdigest();assert sha==r['object']['sha256']
 items.append(dict(path=str(final),sha256=sha,receipt=str(receipt),recipe=f'out/{recipe}/{name}.o.receipt.json',flags=cmd[1:]))
 print(name,sha,flush=True)
(out/'selection.json').write_text(json.dumps(dict(task='T3313',source_commit=commit,objects=items,reused_terminal=json.loads((repo/'out/t3309/selection.json').read_text())['objects'][1]),indent=2)+'\n')
print('PASS: session source/blob/object receipt with integration headers; terminal reused; no bank, link or FTP')
