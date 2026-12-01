import pathlib,subprocess,re,shutil,json
root=pathlib.Path(__file__).resolve().parent;tmp=pathlib.Path('/tmp/me1-build/t1729-tests');tmp.mkdir(parents=True,exist_ok=True)
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,(cmd,p.stdout,p.stderr)
run(['gcc','-std=c11','-pthread','-I'+str(root/'sources'),str(root/'tests/bind.c'),str(root/'sources/profiler.c'),'-o',str(tmp/'bind')]);run([str(tmp/'bind')])
base=(root.parent.parent/'out/variant-C-profiler-only/sources/base/runtime/switch/profiler/switch_capture.c').read_text();candidate=(root/'sources/switch_capture.c').read_text()
for excluded in ['pf_switch_reason(', 'pf_switch_mark_result(', 'visible_reason', 'mark_attempted']:
 assert excluded not in candidate,excluded
def func(s,name):
 start=re.search(r'\b(?:int|void|const char \*)\s*'+name+r'\([^\n]*?\)\s*\{',s).start();i=s.index('{',start);depth=1;j=i+1
 while depth:
  depth+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[start:j]
for f in ['pf_switch_mark','pf_switch_status','sample','pf_switch_init','pf_switch_principal','pf_switch_stop']:assert func(base,f)==func(candidate,f),f
for label,s in [('base',base),('C',candidate)]:
 d=tmp/label;d.mkdir(exist_ok=True)
 for p in (root/'sources').glob('*.h'):shutil.copy(p,d/p.name)
 for p in (root/'tests').glob('*.h'):shutil.copy(p,d/p.name)
 (d/'switch_under_test.c').write_text(s.replace('#include "driver_profile.h"','#include "driver_stub.h"'))
 cmd=['gcc','-std=c11','-O2','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-DPF_BUILD_ENABLE=1','-I'+str(d),str(root/'tests/switch_test.c'),'-o',str(d/'test')]
 if label=='C':cmd.insert(1,'-DEXPECT_TRACE')
 run(cmd);run([str(d/'test')])
print('PASS: bind normal/conflict/deactivate/rebind/capacity; first-fatal once and prior reason; writer bind dump; control/C mark/status; six excluded functions byte-equal')
