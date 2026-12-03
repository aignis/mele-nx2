"""Incremental full executable: only changed replay TU, inherited linked objects by hash."""
from pathlib import Path
import subprocess,json,hashlib,time
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2546');O.mkdir(exist_ok=True)
B=Path('/tmp/me1-build/t2546');B.mkdir(parents=True,exist_ok=True)
old=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2536/full-build.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
git=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git/worktrees/t2521-capture','--work-tree='+str(R)]
commit=subprocess.check_output(git+['rev-parse','HEAD'],cwd=R,text=True).strip()
sources=['renderer/replay/me1_replay.cpp','renderer/replay/frame_v2_reader.h','runtime/switch/source/lift_frame_v2.h','runtime/switch/source/lift_videocore_bridge.c','runtime/switch/source/lift_videocore_bridge.h']
identity={}
for src in sources:
 blob=subprocess.check_output(git+['show',commit+':'+src],cwd=R)
 identity[src]=dict(file=sha(R/src),blob=hashlib.sha256(blob).hexdigest())
 assert identity[src]['file']==identity[src]['blob'],src
rows=[]
def run(cmd,name):
 start=time.time()
 with (O/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=cmd,returncode=p.returncode,seconds=time.time()-start));print(name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
base=['cc','-D_GNU_SOURCE','-std=c11','-O1','-g','-pthread','-Irenderer/base133/layers/01','-Iruntime/switch/source']
run(base+['scripts/t2546/bridge_bank.c','runtime/switch/source/lift_videocore_bridge.c','-Wl,--wrap=malloc,--wrap=free','-o',str(B/'bridge')],'bridge-build')
cmd=next(x['command'] for x in old if x['name']=='full-unit-6');cmd=cmd[:-1]+[str(B/'replay.o')];run(cmd,'replay-unit')
cmd=next(x['command'] for x in old if x['name']=='full-link');inherited={x:sha(x) for x in cmd if x.endswith('.o') or x.endswith('.a')};cmd=[str(B/'replay.o') if x.endswith('/6.o') else x for x in cmd];cmd[-1]=str(O/'me1_replay-linux');run(cmd,'full-link')
for src,v in identity.items():assert sha(R/src)==v['file']
(O/'build.json').write_text(json.dumps(dict(commit=commit,sources=identity,commands=rows,inherited_by_hash=inherited,binary_sha256=sha(O/'me1_replay-linux')),indent=2)+'\n')
