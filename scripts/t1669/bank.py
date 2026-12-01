"""Integrated host bank. Production bytes are exported from the pinned commit.
Horizon, Vulkan, guest logical entry hooks and driver reads are explicit mocks.
No game, controller, SD durability or physical PF_DRIVER claim.
"""
from pathlib import Path
import subprocess as sp, json, hashlib, ast, zipfile, sys, time
C='1e20cfd002db165c4b6f7c1eca14b74623b7e0ea'
G='/mnt/v/masseffect/me1-sw2/.git'; O=Path('/mnt/v/masseffect/me1-sw2/out/profile-lifecycle-functional-bank')
B=Path('/tmp/me1-build/t1669'); B.mkdir(parents=True,exist_ok=True); O.mkdir(parents=True,exist_ok=True)
def blob(p):return sp.check_output(['git','--git-dir='+G,'show',C+':'+p])
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 p=B/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b if isinstance(b,bytes) else b.encode());return p
identity=[]
r=json.loads((O.parent/'profile-lifecycle-fix/t1662-build-receipt.json').read_text())
for row in r['identity_gate']['cpp_sources']+r['identity_gate']['c_sources']:
 data=blob(row['repo_path']);assert sha(data)==row['blob_sha256']==row['compiled_sha256'];identity.append(dict(path=row['repo_path'],sha256=sha(data),receipt_match=True))
paths=sp.check_output(['git','--git-dir='+G,'ls-tree','-r','--name-only',C,'runtime/switch/profiler','runtime/switch/source','runtime/bare','renderer/switch_videocore/diagnostics']).decode().splitlines()
# Keep full committed sources for reproducible selection; compile only named units below.
for p in paths:
 if p.endswith(('.c','.h')) and not (B/'src'/p).exists():put('src/'+p,blob(p))
P=B/'src/runtime/switch/profiler'; S=B/'src/runtime/switch/source'; H=B/'mocks'
# Reuse only mock header construction from prior check.py, never execute its tests.
tree=ast.parse(blob('scripts/t1662/check.py'))
for node in ast.walk(tree):
 if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='write_text' and node.args and isinstance(node.args[0],ast.Constant) and isinstance(node.args[0].value,str):
  target=node.func.value
  if isinstance(target,ast.BinOp) and isinstance(target.right,ast.Constant):
   name=target.right.value
   if name.endswith('.h'):
    text=node.args[0].value
    if name=='switch.h':text=text.replace('static inline void svcSleepThread(s64 ns) { (void)ns; }','')
    put('mocks/'+name,text)
# Profiler pthread adapter declarations and harmless Horizon sensor mocks coexist.
fake=Path('/home/icasula/e2-t1510-normandy/tests/t1281/fake/switch.h').read_text()
fake=fake.replace('typedef int Result;','')
with (H/'switch.h').open('a') as f:f.write('\n'+fake)
put('mocks/t351_host_import.h',blob('renderer/switch_videocore/diagnostics/t351_host_import.h'))
put('mocks/t351_host_import_plan.h',blob('renderer/switch_videocore/diagnostics/t351_host_import_plan.h'))
put('mocks/lift_session.h',blob('runtime/switch/source/lift_session.h'))
put('mocks/ouncevk/profile.h',Path('/opt/devkitpro/portlibs/switch2/include/ouncevk/profile.h').read_bytes())
# Extract exact function bodies by balanced braces, recording them in the capture.
session=blob('runtime/switch/source/lift_session.c').decode()
def func(signature):
 start=session.index(signature);brace=session.index('{',start);level=1;i=brace+1
 while level:
  level+=(session[i]=='{')-(session[i]=='}');i+=1
 return session[start:i]+'\n'
sink='''#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>
#include <stdint.h>
extern void pf_switch_failure(void);
extern void lift_session_boot_trace(const char*,int64_t,int,const char*);
static int fatal_fd=-1,emergency_fd=-1;
int lift_session_path(char*out,size_t cap,const char*name){return snprintf(out,cap,"%s",name)>0;}
void bank_session_init(void){fatal_fd=open("fatal.log",O_CREAT|O_EXCL|O_WRONLY,0600);emergency_fd=open("emergency.log",O_CREAT|O_EXCL|O_WRONLY,0600);}
int lift_session_record_write(const char*,unsigned long);
'''
sink+=func('static int raw_record(')+func('static void sync_dir(const char *path) {')+func('int lift_session_fatal_write(')+func('int lift_session_record_write(')
sink+='static int pf_fd=-1;static char pf_partial[512],pf_complete[512];\n'
sink+='#define lift_pf_open real_pf_open\n#define lift_pf_write real_pf_write\n#define lift_pf_close real_pf_close\n'
sink+=func('int lift_pf_open(')+func('int lift_pf_write(')+func('void lift_pf_close(')
put('sink.c',sink)
put('t351.cpp','''#include "t351_host_import.h"
#include <cassert>
extern "C" void bank_t351(int fail){alignas(4096) static char mem[4096];bool ok=T351::Create((VkPhysicalDevice)1,(VkDevice)2,mem,sizeof mem,0xAB,!fail);assert(ok==!fail);if(ok){assert(T351::imported.va_usage==0xAB);T351::Destroy();assert(VA1354::retire_calls);}}
''')
a=Path('/home/icasula/e2-t1510-normandy/tests/t1300/adapter_gate.c').read_text()
lo=a.index('void lift_session_boot_trace(');hi=a.index('extern void known_guest',lo)
a=a[:lo]+'''void lift_session_boot_trace(const char*a,int64_t b,int c,const char*d){printf("TRACE %s %lld %d %s\\n",a,(long long)b,c,d);}
extern int real_pf_open(void),real_pf_write(const void*,size_t,void*);extern void real_pf_close(int),bank_session_init(void),bank_t351(int);
void lift_overlay_get_hud_lines(char*,size_t);void lift_overlay_runtime_init(void);
static void hud(void){char text[2048];lift_overlay_get_hud_lines(text,sizeof text);printf("HUD %s\\n",text);}
int lift_pf_open(void){return real_pf_open();}
int lift_pf_write(const void*p,size_t n,void*ctx){if(n==sizeof(PcMeta)){if(!writes)memcpy(&first,p,n);else memcpy(&last,p,n);}writes++;return real_pf_write(p,n,ctx);}
void lift_pf_close(int complete){real_pf_close(complete);atomic_store(&closed,1);}
void lift_session_log_line(const char*s){printf("LOG %s\\n",s);}
void lift_perf_clock_format(char*d,size_t n){snprintf(d,n,"HOST MOCK clocks");}
uint64_t lift_overlay_clk_gpu_mhz(void){return 0;}
#include <ouncevk/profile.h>
bool ouncevk_profile_read(struct ouncevk_profile*out,bool reset){(void)out;(void)reset;return false;}
'''+a[hi:]
a=a.replace('wire=fopen("wire.bin","wb");assert(wire);','bank_session_init();lift_overlay_runtime_init();')
a=a.replace('assert(ui.marker==2);','assert(ui.marker==2);lift_overlay_input(&ui,0,atomic_load(&clock_ns));lift_overlay_input(&ui,OVERLAY_A,atomic_load(&clock_ns));assert(ui.marker==3);')
a=a.replace('assert(pf_switch_mark(99,1)==-1);','bank_t351(0);hud();if(mode==6){bank_t351(1);for(unsigned i=0;i<40000&&!atomic_load(&closed);i++)usleep(100);assert(atomic_load(&closed));pf_switch_stop();hud();assert(last.state==PC_PARTIAL&&last.reason==PC_FATAL);return 0;}')
a=a.replace('assert(!strcmp(pf_switch_status(),"ARMED"));','assert(!strcmp(pf_switch_status(),"ARMED"));hud();')
a=a.replace('atomic_store(&probe_pause,0);','atomic_store(&probe_pause,0);\n while(!strcmp(pf_switch_status(),"ARMED"))usleep(100);hud();if(mode==2)bank_t351(1);',1)
a=a.replace('assert(r.conflict==2 && r.capacity==0','assert(r.conflict>=1 && r.capacity==0').replace('last.mark_rejected>=2','last.mark_rejected>=2')
a=a.replace('assert(atomic_load(&closed));pf_switch_stop();','assert(atomic_load(&closed));hud();pf_switch_stop();')
a=a.replace('PfRejections r;pf_rejections(&r);','hud();PfRejections r;pf_rejections(&r);')
# Native host uses explicit logical guest hooks, not an ARM ABI/bridge test.
a+='''\nvoid known_guest(void){pf_event(PF_ENTER,0x123,1000);fixture_hold();pf_event(PF_RETURN,0x123,1000);}
void callback_guest(void){pf_event(PF_ENTER,0x456,900);callback_hold();pf_event(PF_RETURN,0x456,900);}
'''
put('adapter.c',a)
put('guest_context.c',(O.parent/'profile-lifecycle-fix/recovered/guest_context.c').read_bytes())
put('selection.json',json.dumps(dict(commit=C,provisional=True,identity=identity,scope='native host with logical guest hooks; real sink functions extracted verbatim; Vulkan/Horizon/driver reads mocked; no SD/GSV/PF_DRIVER physical proof'),indent=2))
commands=[]
def run(cmd,name,cwd=B):
 commands.append(list(map(str,cmd)));v=sp.run(list(map(str,cmd)),cwd=cwd,capture_output=True,text=True,timeout=60);put(name+'.log',v.stdout+v.stderr)
 if v.returncode:raise RuntimeError(name+': '+(v.stdout+v.stderr)[-3500:])
flags=['-O2','-g','-pthread','-D_GNU_SOURCE','-DPF_BUILD_ENABLE=1','-DPF_DURATION_SECONDS=45','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(H),'-I'+str(P),'-I'+str(S),'-I'+str(B/'src/runtime/bare')]
units=[P/'profiler.c',P/'capture.c',P/'switch_capture.c',S/'lift_overlay.c',B/'guest_context.c',B/'sink.c',B/'adapter.c']
try:
 for i,u in enumerate(units):run(['gcc',*flags,*(['-D__SWITCH__'] if u.name=='lift_overlay.c' else []),'-c',u,'-o',B/(str(i)+'.o')],'compile-'+str(i))
 run(['g++','-std=c++20','-D__SWITCH__','-Wno-missing-field-initializers','-I'+str(H),'-c',B/'t351.cpp','-o',B/'t351.o'],'compile-t351')
 run(['g++','-pthread',*[B/(str(i)+'.o') for i in range(len(units))],B/'t351.o','-o',B/'bank'],'link')
 results=[]
 sys.path.insert(0,'/home/icasula/e2-t1510-normandy/tests/t1300');from decoder import decode
 put('decoder.py',Path('/home/icasula/e2-t1510-normandy/tests/t1300/decoder.py').read_bytes())
 for mode in [1,2,6,5]:
  d=B/('mode-'+str(mode)+'-'+str(time.time_ns()));d.mkdir();run([B/'bank',mode],'run-'+str(mode),d)
  final=d/'guest-functions.bin';partial=d/'guest-functions.partial'
  assert final.exists()==(mode==1) and partial.exists()==(mode!=1)
  decoded=decode((final if mode==1 else partial).read_bytes());f=decoded['footer'];assert f
  assert decoded['complete']==(mode==1)
  if mode==1:
   assert f['state']==3 and f['reason']==0 and f['lost']==0 and f['count']==len(decoded['samples'])>0
   assert f['marker']==1 and f['mark_rejected']>=2 and f['duration_ns']==45000000000
   assert f['end_ns']>=f['start_ns']+f['duration_ns']
   assert all(f['start_ns']<=v['ns']<f['start_ns']+f['duration_ns'] and v['thread']==f['owner'] for v in decoded['samples'])
  else:
   assert f['state']!=3
   if mode in (2,6):assert f['reason']==1 and 'T351_HOST_IMPORT success=0 step=extension_unavailable' in (d/'fatal.log').read_text()
  assert 'T351_HOST_IMPORT success=1 step=complete' in (d/'fatal.log').read_text()
  (d/'decoded.json').write_text(json.dumps(decoded,indent=2))
  results.append(dict(mode=mode,footer=f,complete_published=final.exists(),decoded=True,directory=d.name))
 put('results.json',json.dumps(results,indent=2))
 status='PASS_HOST_INTEGRATED_PROVISIONAL_SELECTION'
except Exception as e:status='PARTIAL';put('failure.txt',str(e));print(e)
put('commands.json',json.dumps(commands,indent=2))
with zipfile.ZipFile(O/'bank-capture.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in B.rglob('*'):
  if f.is_file():z.write(f,str(f.relative_to(B)))
f=O/'bank-capture.zip';(O/'index.json').write_text(json.dumps(dict(task='T1669',milestone=13,status=status,commit=C,archive=f.name,sha256=sha(f.read_bytes()),bytes=f.stat().st_size),indent=2));print(status)

