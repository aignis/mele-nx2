from pathlib import Path
import subprocess,time,json,importlib.util
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3084/qemu');O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3084-qemu');B.mkdir(parents=True,exist_ok=True)

def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
allocator=block((W/'renderer/base133/layers/09/liverpool.cpp').read_text(),'u64 Liverpool::SubmitOwnedGfx(')
cpp=(W/'scripts/t3080/allocator.inc').read_text(encoding='utf-8-sig')+allocator.replace('Liverpool::','Gpu::')+'\n'+(W/'scripts/t3082/trigger.cpp').read_text(encoding='utf-8-sig')
cpp=cpp.replace(' uint32_t words[]=', ' T2004::Queue<Gpu> q;Gpu gpu;\n uint32_t words[]=')
cpp=cpp.replace('{T3077::Record r(&d,1,nullptr,0);r.Publish(101);}', 'bool fault=false;q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});')
cpp=cpp.replace('{T3077::Record r(&d,1,nullptr,0);r.Publish(102);}', 'q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});assert(gpu.cp_submit_requested==102);')
cpp=cpp.replace('\n bank_init();','\n lift_r0v3_arm();assert(!lift_r0v3_enabled());assert(strstr(lift_r0v3_status_text(),"OFF"));bank_init();')
overlay=(W/'runtime/switch/source/lift_overlay.c').read_text()
facade=block(overlay,'uint32_t lift_overlay_runtime_input(')
prefix='''#include "lift_overlay.h"
#include <string.h>
#include <stdio.h>
extern void lift_r0v3_ack_status(void) __attribute__((weak));
extern unsigned lift_overlay_diagnostic_count(void) __attribute__((weak));
extern void lift_overlay_diagnostic_line(unsigned,char*,size_t) __attribute__((weak));
static LiftOverlay g_ui;
static unsigned g_revision,g_open,g_submenu,g_selected,g_marker,g_refresh_ms,g_hud,g_apm,g_fps,g_resolution_pending,g_resolution_applied;
static void runtime_save(void){}
void lift_overlay_log(const char *fmt,...){(void)fmt;}
void bank_init(void){lift_overlay_init(&g_ui);}
'''
(B/'facade.c').write_text(prefix+facade)
for src,name in [(W/'runtime/switch/source/lift_overlay.c','overlay'),(B/'facade.c','facade')]:
 subprocess.run(['aarch64-linux-gnu-gcc','-O1','-g','-I'+str(W/'runtime/switch/source'),'-c',str(src),'-o',str(B/(name+'.o'))],check=True)
(B/'trigger.cpp').write_text(cpp)
(O/'allocator-source.cpp').write_text(allocator)
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-g','-pthread','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-I'+str(W/'renderer/base133/layers/01'),str(B/'trigger.cpp'),str(B/'overlay.o'),str(B/'facade.o'),'-I'+str(W/'runtime/switch/source'),*[str(W/'runtime/switch/source/t2736'/p) for p in ['capture.cpp','profile.cpp','cpu_sample.cpp']],'-o',str(B/'trigger')]
objects=[str(B/'overlay.o'),str(B/'facade.o')]
for i,src in enumerate([B/'trigger.cpp',*[W/'runtime/switch/source/t2736'/p for p in ['capture.cpp','profile.cpp','cpu_sample.cpp']]]):
 c=cmd[:cmd.index(str(B/'trigger.cpp'))]+['-I'+str(W/'runtime/switch/source'),'-c',str(src),'-o',str(B/(str(i)+'.o'))]
 p=subprocess.run(c,capture_output=True,text=True);(O/(str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;objects.append(str(B/(str(i)+'.o')))
subprocess.run(['aarch64-linux-gnu-gcc','-pthread',*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(B/'trigger')],check=True)
import uuid
run_dir=B/('run-'+uuid.uuid4().hex);run_dir.mkdir()
p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'trigger')],cwd=run_dir,capture_output=True,text=True,timeout=60);(O/'trigger.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('r',W/'scripts/t3077/read.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
f=max((run_dir/'sdmc:/switch').glob('*.partial'),key=lambda p:p.stat().st_mtime_ns);x=r.read(f);assert x['submits']==2 and {p['frame'] for p in x['rows']}=={8} and [p['ticket'] for p in x['rows']]==[101,102];(O/'trigger-analysis.json').write_text(json.dumps(x,indent=2));print('PASS HUD chord/navigation/A: READY to active, duplicate preserves tickets101/102 epoch, closed acknowledgment remains hidden without restart')

import hashlib
(O/'receipt.json').write_text(json.dumps(dict(status='PASS_QEMU_CORTEX_A53',scope='Actual HUD facade, owned queue/allocator and capture/profile/sample; controlled CP/GPU boundaries, no Horizon or physical claim',off_default=True,duplicate_preserves_epoch=True,tickets=[101,102],analysis_sha256=hashlib.sha256((O/'trigger-analysis.json').read_bytes()).hexdigest(),binary_sha256=hashlib.sha256((B/'trigger').read_bytes()).hexdigest(),sources={str(p.relative_to(W)):hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in [W/'runtime/switch/source/lift_overlay.c',W/'runtime/switch/source/t2736/capture.cpp',W/'renderer/base133/layers/09/liverpool.cpp',W/'scripts/t3082/trigger.cpp']},generated_sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [B/'trigger.cpp',B/'facade.c']},compile_template=cmd,command=['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'trigger')],cwd=str(run_dir)),indent=2))
