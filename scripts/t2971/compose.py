"""Validate E4's prepared delta and optionally link; run under Ubuntu WSL."""
import argparse, hashlib, json, os, subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');a=p.parse_args()
base=Path('/mnt/v/masseffect/me1-sw2/out');out=base/'t2971';out.mkdir(exist_ok=True)
r=json.loads((base/'t2968/receipt.json').read_text());cwd=Path(r['link_cwd'])
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd='/home/icasula/e4-t2889-masseffect-nx',text=True).strip()
records=[]
for x in r['objects']:
 if x['variant']!='ON':continue
 src=Path(x['source']);rel=src.relative_to('/home/icasula/e4-t2889-masseffect-nx').as_posix()
 blob=subprocess.check_output(['git','show',r['commit']+':'+rel],cwd='/home/icasula/e4-t2889-masseffect-nx')
 assert hashlib.sha256(blob).hexdigest()==x['blob_sha256']==x['source_sha256']==sha(src),rel
 assert sha(x['object'])==x['object_sha256'],x['object']
 records.append(x)
cmd=r['link_command'].copy();cmd[cmd.index('-o')+1]=str(out/'t2957-composed.elf')
cmd=[('-Wl,-Map,'+str(out/'t2957-composed.map')) if t.startswith('-Wl,-Map,') else t for t in cmd]
inputs=[]
for t in cmd[1:]:
 if t.endswith(('.o','.a')):
  f=Path(t);f=f if f.is_absolute() else cwd/f
  assert f.is_file(),str(f)
  inputs.append(dict(path=str(f),sha256=sha(f),bytes=f.stat().st_size))
assert sha(base/'t2905/unwind-dw2.o')=='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b'=='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b'
assert all(x['object'] in cmd for x in records)
receipt=dict(task='T2971',base_commit='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',fork_commit=r['commit'],objects=records,inputs=inputs,link_command=cmd,link_cwd=str(cwd),link_executed=False,prepare_sha256=sha(base/'t2968/receipt.json'))
(out/'prepared.json').write_text(json.dumps(receipt,indent=2)+'\n')
if a.execute:
 remote=git('ls-remote','origin','refs/heads/entrega/2968-probe-optin');assert r['commit'] in remote,remote
 assert not (out/'t2957-composed.elf').exists(),'Do not overwrite preserved outputs'
 os.environ['DEVKITPRO']='/opt/devkitpro'
 with (out/'link.log').open('w') as log:subprocess.run(cmd,cwd=cwd,check=True,stdout=log,stderr=subprocess.STDOUT)
 for x in inputs:assert sha(x['path'])==x['sha256']
 text=(out/'t2957-composed.map').read_text();assert 'libgcc.a(unwind-dw2.o)' not in text
 receipt.update(link_executed=True,elf_sha256=sha(out/'t2957-composed.elf'),map_sha256=sha(out/'t2957-composed.map'))
 (out/'link-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS',len(records),'changed objects;',len(inputs),'explicit link inputs; executed=',a.execute)

