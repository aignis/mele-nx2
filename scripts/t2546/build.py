"""Incremental full executable: only changed replay TU, inherited linked objects by hash."""
from pathlib import Path
import subprocess,json,hashlib,time,sys
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2546');O.mkdir(exist_ok=True)
B=Path('/tmp/me1-build/t2546');B.mkdir(parents=True,exist_ok=True)
old=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2536/full-build.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
git=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git/worktrees/t2521-capture','--work-tree='+str(R)]
commit=subprocess.check_output(git+['rev-parse','HEAD'],cwd=R,text=True).strip()
sources=['renderer/replay/shadps4_formats.cpp','renderer/replay/shadps4/video_core/renderer_vulkan/liverpool_to_vk.cpp','renderer/replay/shadps4/common/number_utils.cpp','renderer/replay/shadps4_tiling.cpp','renderer/replay/shadps4_rt.cpp','renderer/replay/shadps4/video_core/amdgpu/tiling.cpp','renderer/replay/me1_replay.cpp','renderer/replay/frame_v2_reader.h','runtime/switch/source/lift_frame_v2.h','runtime/switch/source/lift_videocore_bridge.c','runtime/switch/source/lift_videocore_bridge.h']
identity={}
for src in sources:
 blob=subprocess.check_output(git+['show',commit+':'+src],cwd=R)
 actual=(R/src).read_bytes()
 normalized=actual.replace(b'\r\n',b'\n')
 if actual!=blob and normalized==blob:(R/src).write_bytes(normalized)
 identity[src]=dict(file=sha(R/src),blob=hashlib.sha256(blob).hexdigest(),line_endings_normalized=actual!=blob and normalized==blob)
 assert identity[src]['file']==identity[src]['blob'],src
rows=[]
def run(cmd,name):
 start=time.time()
 with (O/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=cmd,returncode=p.returncode,seconds=time.time()-start));print(name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
base=['cc','-D_GNU_SOURCE','-std=c11','-O1','-g','-pthread','-Irenderer/base133/layers/01','-Iruntime/switch/source']
run(base+['scripts/t2546/bridge_bank.c','runtime/switch/source/lift_videocore_bridge.c','-Wl,--wrap=malloc,--wrap=free','-o',str(B/'bridge')],'bridge-build')
started=datetime.now(timezone.utc).isoformat();start=time.time()
if '--full' in sys.argv:
 # The previously authorized complete Linux recipe, with task-specific outputs.
 recipe=(R/'scripts/t2536/build_full.py').read_text().replace('out/t2536','out/t2546').replace('me1-build/t2536','me1-build/t2546')
 exec(compile(recipe,'scripts/t2536/build_full.py[task=t2546]','exec'),globals())
 inherited={}
else:
 old=json.loads((O/'full-build.json').read_text())
 cmd=next(x['command'] for x in old if x['name']=='full-unit-6');run(cmd,'replay-unit')
 cmd=next(x['command'] for x in old if x['name']=='full-link');inherited={x:sha(x) for x in cmd if x.endswith('.o') or x.endswith('.a')};run(cmd,'full-link')
ended=datetime.now(timezone.utc).isoformat();seconds=time.time()-start
for src,v in identity.items():assert sha(R/src)==v['file']
(O/'build.json').write_text(json.dumps(dict(commit=commit,mode="complete" if "--full" in sys.argv else "incremental",start_utc=started,end_utc=ended,seconds=seconds,sources=identity,commands=rows,inherited_by_hash=inherited,binary_sha256=sha(O/'me1_replay-linux')),indent=2)+'\n')
