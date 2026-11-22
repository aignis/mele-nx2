"""PC regression of the bounded adapter; does not execute video_core or a submit."""
import argparse, hashlib, json, subprocess
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); a=p.parse_args()
r=Path(__file__).resolve().parents[1]; out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
cc=Path('C:/Program Files/LLVM/bin/clang++.exe'); src=r/'tests/upstream/guest_memory.cpp'
old=subprocess.check_output(['git','-C',str(r),'show','773007b:renderer/offscreen/guest_memory.h'])
(out/'guest_memory_baseline.h').write_bytes(old)
results=[]
for mode in ['baseline','adapted']:
 exe=out/(mode+'.exe');cmd=[str(cc),'-std=c++20','-O2',str(src),'-o',str(exe)]
 if mode=='baseline':cmd+=['-DME1_GUEST_MEMORY_HEADER="'+str(out/'guest_memory_baseline.h').replace(chr(92),'/')+'"']
 build=subprocess.run(cmd,capture_output=True,text=True);(out/(mode+'-build.txt')).write_text(build.stdout+build.stderr)
 if build.returncode: raise RuntimeError(build.stderr)
 run=subprocess.run([str(exe)],capture_output=True,text=True);(out/(mode+'.txt')).write_text(run.stdout+run.stderr)
 expected=1 if mode=='baseline' else 0
 results.append(dict(mode=mode,command=cmd,exit=run.returncode,expected_exit=expected,output=run.stdout,binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
 if run.returncode!=expected: raise RuntimeError('unexpected result: '+mode)
manifest=dict(base='773007b845938b98fb78c17697d8f669c93bf5c9',scope='adapter only; no GPU, caches or Liverpool execution',results=results,sources=[dict(path=str(f.relative_to(r)),sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in [src,r/'renderer/offscreen/guest_memory.h',Path(__file__)]])
(out/'results.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(results,indent=2))
