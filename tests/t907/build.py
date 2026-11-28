#!/usr/bin/env python3
from pathlib import Path
import sys,json,subprocess,shutil,hashlib,os
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);project=out/'project';rows=[]
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def run(cmd,name,cwd=None):
 cmd=list(map(str,cmd));print(name,flush=True)
 with (out/(name+'.log')).open('w') as stream:q=subprocess.run(cmd,cwd=cwd,stdout=stream,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=cmd,cwd=str(cwd),rc=q.returncode));(out/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert not q.returncode,(name,str(out/(name+'.log')))
ignore=shutil.ignore_patterns('build','build-*','*.o','*.d','*.elf','*.nro','__pycache__')
for rel in ['runtime/host','runtime/bare','runtime/switch/source','scripts','tools']:shutil.copytree(root/rel,project/rel,ignore=ignore)
f=project/'runtime/switch/source/lift_hle_io.c';s=f.read_text();needle='    if (!spec || !*spec) return 0;';assert s.count(needle)==1;s=s.replace(needle,'''    if (!spec || !*spec) {
 static int periodic=-1;static unsigned last_mask;if(periodic<0){const char*p=getenv("ME1_CROSS_PERIODIC");periodic=p&&*p=='1';}if(!periodic)return 0;
 uint64_t elapsed=now_us()-t0;uint32_t mask=(elapsed%5000000u<500000u)?ME1_PAD_CROSS:0;
 if(mask!=last_mask){me1_pad_edge_count++;printf("PAD_PERIODIC us=%llu mask=0x%x\\n",(unsigned long long)elapsed,mask);last_mask=mask;}extern void t886_pad(uint32_t);t886_pad(mask);return mask;
 }''');f.write_text(s)
# Observe actual flip in GNM, including FAST_HLE routes.
gnm=project/'runtime/bare/gnm/gnm_driver.c'
gs=gnm.read_bytes().decode()
target='        me1_log("[vo] SubmitFlip n=", vo_flips);'
assert gs.count(target)==1
gs=gs.replace(target,target+'\n        {extern void t886_flip_marker(uint64_t);t886_flip_marker(vo_flips);}')
gnm.write_bytes(gs.encode())
# Preserve the four exact T701 observation chunks and their callback semantics.
session=(root/'runtime/switch/source/lift_session.c').read_text()
begin=session.index('static uint64_t fixed720_us(void)')
end=session.index('static int t633_sink',begin)
adapter='#include <errno.h>\n#include <time.h>\n#include "lift_fixed720_decode.h"\n#include "lift_guest_arena.h"\n'+session[begin:end]
(project/'runtime/host/fixed720_host.c').write_text(adapter)
mf=project/'runtime/host/Makefile'
ms=mf.read_bytes().decode().replace('OFILES :=','OBJS += lift_fixed720_probe fixed720_host\nOFILES :=')
ms+='\n$(BUILD)/lift_fixed720_probe.o: $(SRC)/lift_fixed720_probe.S | $(BUILD)\n\t$(CC) $(CFLAGS) -c $< -o $@\n$(BUILD)/fixed720_host.o: fixed720_host.c | $(BUILD)\n\t$(CC) $(CFLAGS) -c $< -o $@\n'
ms+='\nbench-objects: $(OFILES) cpu-abi-check\n'
mf.write_text(ms)
build=out/'build';build.mkdir();shutil.copyfile('/home/icasula/e2-integration-me1/out/t579-qemu/bench/build/filelist.txt',build/'filelist.txt')
import shlex
corpus=[Path(x) for x in shlex.split(Path('/home/icasula/e2-t72-all-in-one/out/t72/switch-corpus.rsp').read_text())];assert len(corpus)==466
differences=[]
base=Path('/home/icasula/e2-t72-all-in-one')
original={x['name']:x['sha256'] for x in json.loads((root/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']}
overlay=json.loads((base/'out/t72/corpus-overlay.json').read_text())
for obj in corpus: assert sha(obj)==(overlay[obj.name]['sha256'] if obj.name in overlay else original[obj.name])
(out/'corpus-verification.json').write_text(json.dumps([dict(path=str(x),sha256=sha(x),overlay=x.name in overlay) for x in corpus],indent=2))

cmd=['make','-j2','bench-objects','BUILD='+str(build),'ARTIFACT_ROOT='+str(root),'CORPUS='+' '.join(map(str,corpus)),'VC_MOCK=1','OODLE=1','HEAP=1','HOST_AUDIO_PACED=1','EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE -DLIFT_CONTEXT_ASSERT'];run(cmd,'host-build',project/'runtime/host')
flags=['-O2','-g','-fno-omit-frame-pointer','-pthread'];run(['aarch64-linux-gnu-gcc',*flags,'-c',root/'tests/t886/observe.c','-o',out/'perturb.o'],'seed-wrapper-build')
run(['aarch64-linux-gnu-gcc',*flags,'-c',root/'tests/t899/capture.c','-o',out/'capture.o'],'capture-build')
run(['aarch64-linux-gnu-gcc',*flags,'-c',root/'tests/t907/time.c','-o',out/'time.o'],'time-build')
objs=sorted(build.glob('*.o'));exe=out/'lift-host-t344';wrap=['-Wl,--wrap='+name for name in ['hle_dispatch_frame','pthread_mutex_lock','pthread_mutex_unlock','me1_diag_block','me1_gnm_dispatch','me1_io_hle','me1_thread_create','lift_fast_timecounter']];cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-Wl,--no-gc-sections',*wrap,'-Wl,-Map='+str(out/'link.map'),'-o',exe,*objs,out/'perturb.o',out/'capture.o',out/'time.o','-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-Wl,--end-group',*corpus];run(cmd,'seeded-link')
image=Path('/home/icasula/e2-integration-me1/out/t579-qemu/bench/guest_image.bin');result=dict(binary=str(exe),binary_sha256=sha(exe),reference_binary='/home/icasula/e2-09-qemu-gate-20261124/mock-build/lift-host',reference_sha256='e06d844d2a2e4e307fe7263889fc1f5176f19431b85140f2f98aaa6e95ed6800',image=str(image),image_sha256=sha(image),native_threads=True,profile='72 exact 885e9288; Linux host adaptation, six-core flags, affinity 0/1 at run',source_root=str(root),project=str(project),sdk_nro=str(root/'runtime/switch/72-all-in-one-ME1.nro'),scope='AArch64 CPU/runtime with VC mock and paced silent audio; no NVK/Horizon/menu FPS',corpus_count=466,capture_protocol='t897-capture-v1',capture_producer='T899 harness wrappers',qemu_timer_delta=differences,objects=[dict(path=str(f),sha256=sha(f)) for f in [*objs,*corpus,out/'perturb.o',out/'capture.o',out/'time.o']],runtime_sources=[dict(path=str(f),sha256=sha(f)) for f in (root/'runtime/switch/source').glob('*') if f.is_file()]);(out/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('HOST_CANDIDATE_READY',flush=True)
