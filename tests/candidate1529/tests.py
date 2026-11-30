from pathlib import Path
import subprocess,re,json
W=Path(__file__).resolve().parent
P=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity-gating-fixed');P.mkdir(exist_ok=True)
s=Path('/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-runtime/profiler/switch_capture.c').read_text()
a=s.index('const char *pf_switch_status(void)');b=s.index('static uint64_t now',a)
getter=s[a:b].replace('pf_switch_status','test_raw_status')
enums=re.search(r'enum \{ PC_OFF.*?\};',Path('/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-runtime/profiler/capture.h').read_text()).group()
c='#include <stdatomic.h>\n'+enums+'\nstatic atomic_uint visible;\nvoid test_status(unsigned s){atomic_store(&visible,s);}\n'+getter
(P/'runtime-status.c').write_text(c)
subprocess.run(['gcc','-std=c11','-fsanitize=address,undefined','-c',str(P/'runtime-status.c'),'-o','/tmp/t1529-status.o'],check=True)
results=[]
for old in [True,False]:
 header=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity/source') if old else W
 exe='/tmp/t1529-old' if old else '/tmp/t1529-fixed'
 cmd=['g++','-std=c++20','-pthread','-fsanitize=address,undefined','-g',str(W/'gating_check.cpp'),'-I'+str(header),'/tmp/t1529-status.o','-o',exe]
 if old:cmd+=['-DOLD_TEST']
 subprocess.run(cmd,check=True)
 r=subprocess.run([exe],capture_output=True,text=True);assert r.returncode==(7 if old else 0),r.stdout+r.stderr
 print(r.stdout.strip(),flush=True);results.append({'old':old,'expected_returncode':r.returncode,'stdout':r.stdout.strip()})
(P/'gating-tests.json').write_text(json.dumps({'status':'PASS','effective_getter':'literal source from runtime 06a3fc77; C11 atomic visible','results':results},indent=2))
