#!/usr/bin/env python3
from pathlib import Path
import sys,json,subprocess,shutil,hashlib,os
from verify_host_sources import snapshot,sha as generator_sha
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False);project=out/'project';rows=[]
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def run(cmd,name,cwd=None):
 cmd=list(map(str,cmd));print(name,flush=True)
 with (out/(name+'.log')).open('w') as stream:q=subprocess.run(cmd,cwd=cwd,stdout=stream,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=cmd,cwd=str(cwd),rc=q.returncode));(out/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert not q.returncode,(name,str(out/(name+'.log')))
ignore=shutil.ignore_patterns('build','build-*','*.o','*.d','*.elf','*.nro','__pycache__')
for rel in ['runtime/host','runtime/bare','runtime/switch/source','scripts','tools']:shutil.copytree(root/rel,project/rel,ignore=ignore)
generator_inputs=snapshot(root,project)
# Only trace and input-control overlays; native startup, B4 IO exclusion and
# paced audio remain from the exact candidate sources.
f=project/'runtime/host/main.c';s=f.read_text().replace('#include <sys/time.h>','#include <sys/time.h>\n#include <time.h>');s=s.replace('static void host_sample(int signal_number, siginfo_t *info, void *context) {','''extern volatile uint64_t e2_guest_blocks;
extern uint64_t lift_render_flips(void);extern unsigned lift_fast_hle_calls;
static void host_sample(int signal_number, siginfo_t *info, void *context) {
 struct timespec now;clock_gettime(CLOCK_MONOTONIC,&now);dprintf(1,"E2_PROGRESS mono_ns=%llu blocks=%llu flips=%llu fast=%u\\n",(unsigned long long)now.tv_sec*1000000000ull+now.tv_nsec,(unsigned long long)__atomic_load_n(&e2_guest_blocks,__ATOMIC_RELAXED),(unsigned long long)lift_render_flips(),__atomic_load_n(&lift_fast_hle_calls,__ATOMIC_RELAXED));''');f.write_text(s)
f=project/'runtime/switch/source/lift_dispatch.c';s=f.read_text();old='uint64_t me1_diag_block(uint64_t block) { lift_quota_tick(); return block; }';assert old in s;s=s.replace(old,'volatile uint64_t e2_guest_blocks; uint64_t me1_diag_block(uint64_t block) { __atomic_fetch_add(&e2_guest_blocks,1,__ATOMIC_RELAXED); lift_quota_tick(); return block; }');f.write_text(s)
f=project/'runtime/switch/source/lift_hle_io.c';s=f.read_text();needle='    if (!spec || !*spec) return 0;';assert s.count(needle)==1;s=s.replace(needle,'''    if (!spec || !*spec) {
 static int periodic=-1;static unsigned last_mask;if(periodic<0){const char*p=getenv("ME1_CROSS_PERIODIC");periodic=p&&*p=='1';}if(!periodic)return 0;
 uint64_t elapsed=now_us()-t0;uint32_t mask=(elapsed%5000000u<500000u)?ME1_PAD_CROSS:0;
 if(mask!=last_mask){me1_pad_edge_count++;printf("PAD_PERIODIC us=%llu mask=0x%x\\n",(unsigned long long)elapsed,mask);last_mask=mask;}return mask;
 }''');needle='    LIFT_DIAG_PUTS("IME_NAME opened backend=internal");';assert needle in s;s=s.replace(needle,'''    {extern volatile uint64_t e2_guest_blocks;extern uint64_t lift_render_flips(void);extern unsigned lift_fast_hle_calls;printf("E2_IME mono_us=%llu blocks=%llu flips=%llu fast=%u\\n",(unsigned long long)now_us(),(unsigned long long)__atomic_load_n(&e2_guest_blocks,__ATOMIC_RELAXED),(unsigned long long)lift_render_flips(),__atomic_load_n(&lift_fast_hle_calls,__ATOMIC_RELAXED));}
'''+needle);f.write_text(s)
build=out/'build';build.mkdir();shutil.copyfile('/home/icasula/e1-t22-two-core-game/paced-build/filelist.txt',build/'filelist.txt')
corpus=sorted(Path('/home/icasula/e1-t22-two-core-evidence/qemu-corpus').glob('*.o'));assert len(corpus)==466
expected={x['name']:x['sha256'] for x in json.loads((root/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']};differences=[f.name for f in corpus if sha(f)!=expected[f.name]];assert differences==['code_006.o'],differences
cmd=['make','-j2','all','BUILD='+str(build),'ARTIFACT_ROOT='+str(root),'CORPUS='+' '.join(map(str,corpus)),'VC_MOCK=1','OODLE=1','HEAP=1','HOST_AUDIO_PACED=1','EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE'];run(cmd,'host-build',project/'runtime/host')
flags=['-O2','-g','-fno-omit-frame-pointer','-pthread'];run(['aarch64-linux-gnu-gcc',*flags,'-c',root/'tests/t84_qemu/perturb.c','-o',out/'perturb.o'],'seed-wrapper-build')
objs=sorted(build.glob('*.o'));exe=out/'lift-host-t135';wrap=['-Wl,--wrap='+name for name in ['hle_dispatch_frame','pthread_mutex_lock','pthread_mutex_unlock']];cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-Wl,--no-gc-sections',*wrap,'-Wl,-Map='+str(out/'link.map'),'-o',exe,*objs,out/'perturb.o','-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-Wl,--end-group',*corpus];run(cmd,'seeded-link')
generated_gnm=dict(path=str(build/'sw_gnm_driver.c'),sha256=generator_sha(build/'sw_gnm_driver.c'))
image=Path('/home/icasula/e1-t22-two-core-game/guest_image.bin');result=dict(generator_inputs=generator_inputs,generated_gnm=generated_gnm,binary=str(exe),binary_sha256=sha(exe),reference_binary='/home/icasula/e2-09-qemu-gate-20261124/mock-build/lift-host',reference_sha256='e06d844d2a2e4e307fe7263889fc1f5176f19431b85140f2f98aaa6e95ed6800',image=str(image),image_sha256=sha(image),native_threads=True,profile='six available host CPUs; native owners enabled, T73/T75 target policy compiled; Horizon affinity validated separately in NRO',source_root=str(root),project=str(project),sdk_nro=str(root/'dist/13-ME1-09-multicore-graphics.nro'),scope='AArch64 CPU/runtime with VC mock and paced silent audio; no NVK/Horizon/menu FPS',corpus_count=466,qemu_timer_delta=differences,objects=[dict(path=str(f),sha256=sha(f)) for f in [*objs,*corpus,out/'perturb.o']],runtime_sources=[dict(path=str(f),sha256=sha(f)) for f in (root/'runtime/switch/source').glob('*') if f.is_file()]);(out/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('HOST_CANDIDATE_READY',flush=True)
