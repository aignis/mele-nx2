"""Partial build, deliberately never emits integration rsp while five sources are absent."""
from pathlib import Path
import subprocess,json,hashlib,concurrent.futures,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t823';d=out/'switch';d.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
jobs={'sw_trampoline.o':'runtime/bare/trampoline.S','bare_dispatch_guest.o':'runtime/bare/dispatch_guest.S','bare_guest_call.o':'runtime/bare/guest_call.S','sw_threads_asm.o':'runtime/bare/threads.S','bare_bink_yield.o':'runtime/bare/bink_yield.S','bare_oodle_hle.o':'runtime/bare/oodle_hle.S','lift_spin_yield.o':'runtime/switch/source/lift_spin_yield.S','guest_context_asm.o':'runtime/bare/guest_context.S'}
rows=[]
for name,source in jobs.items():
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-march=armv8.5-a','-mtp=soft','-fPIE','-MD','-D__SWITCH__','-DLIFT_CONTEXT_ASSERT','-I'+str(r/'runtime/bare'),'-c',str(r/source),'-o',str(d/name)]
 x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
 rows.append(dict(object=str(d/name),sha256=sha(d/name),command=cmd))
(d/'objects.json').write_text(json.dumps(rows,indent=2));print('SWITCH_ASSEMBLY_PASS',len(rows),flush=True)
manifest=json.loads((out/'corpus.json').read_text());c=out/'corpus-objects';c.mkdir(exist_ok=True)
def one(row):
 src=Path(row['output']);assert sha(src)==row['output_sha256'];obj=c/(src.stem+'.o')
 cmd=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a','-MD','-c',str(src),'-o',str(obj)]
 x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
 assert sha(Path(row['input']))==row['input_sha256']
 return dict(object=str(obj),sha256=sha(obj),command=cmd)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,manifest))
(c/'objects.json').write_text(json.dumps(rows,indent=2));print('AVAILABLE_CORPUS_PASS',len(rows),flush=True)
