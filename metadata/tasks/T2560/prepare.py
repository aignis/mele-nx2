"""Prepare E2 link response; no compilation/linking and never overwrites input."""
from pathlib import Path
import argparse,json,hashlib,shlex
p=argparse.ArgumentParser();p.add_argument('input_rsp',type=Path);p.add_argument('output_rsp',type=Path);p.add_argument('--mode',choices=['candidate','reference'],default='candidate');p.add_argument('--root',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'));a=p.parse_args()
r=json.loads(Path(__file__).with_name('recipe.json').read_text())
for mode in ['candidate','reference']:
 path=a.root/r[mode];assert hashlib.sha256(path.read_bytes()).hexdigest()==r[mode+'_sha256'],path
assert a.input_rsp.resolve()!=a.output_rsp.resolve();assert not a.output_rsp.exists()
s=a.input_rsp.read_text();tokens=shlex.split(s);ref=str(a.root/r['reference']);candidate=str(a.root/r['candidate'])
assert tokens.count(ref)==1,'Expected exact F4 renderer archive once; use canonical Linux paths'
removed=[]
if a.mode=='candidate':
 kept=[]
 for token in tokens:
  if Path(token).name in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']:
   removed.append(token);continue
  kept.append(candidate if token==ref else token)
 s='\n'.join(shlex.quote(t) for t in kept)+'\n'
 # GCC response files support shell-like single/double quoting.
with a.output_rsp.open('x') as f:f.write(s)
print(json.dumps(dict(mode=a.mode,response=str(a.output_rsp),removed_overrides=removed,sha256=hashlib.sha256(s.encode()).hexdigest())))
