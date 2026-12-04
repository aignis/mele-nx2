from pathlib import Path
import subprocess,time,json,importlib.util
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3147');O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3147');B.mkdir(parents=True,exist_ok=True)

TASK=W
import hashlib,uuid
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3125';EXPECTED='c429284870254fef524a92a92bb680b39904ff3a07eab875f0727cb6eec9118f'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
reader=O/'reader.py';reader.write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','2b4e97e22a7c13137de8ae206149a1fe40376708:scripts/t3129/analyze.py']))
def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
allocator=block((W/'renderer/base133/layers/09/liverpool.cpp').read_text(),'u64 Liverpool::SubmitOwnedGfx(')
base=(W/'scripts/t3080/allocator.inc').read_text(encoding='utf-8-sig').replace(' u64 SubmitOwnedGfx(', ' void Drain(unsigned stop=0);u64 SubmitOwnedGfx(')
base=base.replace('bool IsSubmitComplete(u64){return false;}bool WaitSubmitTicket(u64){return false;}','u64 completed{};bool IsSubmitComplete(u64 t){return t<=completed;}bool WaitSubmitTicket(u64 t){return IsSubmitComplete(t);}')
base=base.replace('{co_return;}', '{T3018::Packet packet(0,0xc0001000);volatile unsigned acc=0;for(unsigned i=0;i<10000;++i)acc=acc+i;co_return;}',1)
cpp='#include "t3018_profile.h"\n#include "t3147_capture.h"\n'+base+allocator.replace('Liverpool::','Gpu::')+'\n'+(TASK/'scripts/t3147/fixture.cpp').read_text()
overlay=(W/'runtime/switch/source/lift_overlay.c').read_text()
facade=block(overlay,'uint32_t lift_overlay_runtime_input(')
prefix='''#include "lift_overlay.h"
#include <string.h>
#include <stdio.h>
extern void lift_vc_present_mark(void) __attribute__((weak));
void lift_profile_mark(uint64_t ms){(void)ms;}
extern void lift_r0v3_ack_status(void) __attribute__((weak));
extern unsigned lift_overlay_diagnostic_count(void) __attribute__((weak));
extern void lift_overlay_diagnostic_line(unsigned,char*,size_t) __attribute__((weak));
static LiftOverlay g_ui;
static unsigned g_revision,g_open,g_submenu,g_selected,g_marker,g_refresh_ms,g_hud,g_apm,g_fps,g_resolution_pending,g_resolution_applied;
static void runtime_save(void){}
void lift_overlay_log(const char *fmt,...){(void)fmt;}
void bank_init(void){lift_overlay_init(&g_ui);}
'''
(B/'facade.c').write_text(prefix+facade+'\nunsigned bank_open(void){return g_ui.open;}\n')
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
import shutil
results=[]
for mode in ['complete','cut','writefail']:
 run_dir=O/('run-'+mode+'-'+uuid.uuid4().hex);run_dir.mkdir()
 p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'trigger'),mode],cwd=run_dir,capture_output=True,text=True,timeout=60);(run_dir/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 if mode in ('complete','cut'):
  spec=importlib.util.spec_from_file_location('reader',reader);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);d=mod.run(run_dir);(run_dir/'analysis.json').write_text(json.dumps(d,indent=2));assert d['status']==('COMPLETE' if mode=='complete' else 'INCOMPLETE'),d
  assert {t['ticket'] for t in d['captures'][0]['tickets']}==({102,103,104} if mode=='complete' else {102,103})
  receipt=json.loads(next(run_dir.rglob('*.tickets.json')).read_text());assert receipt['completed']==(3 if mode=='complete' else 2)
  assert all(t['bindings']==t['expected_bindings']==2 for t in receipt['tickets'])
 results.append(dict(mode=mode,result='PASS',run=str(run_dir)));print('PASS',mode,flush=True)
(O/'test.json').write_text(json.dumps(dict(results=results,binary_sha256=sha(B/'trigger'),limits='Local development QEMU bank; no final NRO/image claim'),indent=2))
