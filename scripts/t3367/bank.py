from pathlib import Path
import subprocess,json,re
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3367');O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3367-bank');B.mkdir(exist_ok=True)
s=(W/'renderer/base133/layers/01/blackbox116.h').read_text();prefix=s[:s.index('// One fatal owner')].replace('#include "va1354.h"','')+'\n}\n';(B/'recording.h').write_text(prefix)
code='''#include <cassert>
#define T3367_BLACKBOX_GUARD 1
#include "recording.h"
int state;
extern "C" int lift_diag_enabled(){return state;}
int main(){using namespace Blackbox116;
 state=0;Create(1,42,128);Life(3,1,42);Address(42,123);Observed(2,1);uint64_t f=0;Use(1,42,3,f);Dispatch d{};dispatches.Publish(d);
 assert(generations==0&&events.next==0&&observations.next==0&&dispatches.next==0);assert(!registry_lock.test_and_set());registry_lock.clear();
 state=1;Create(1,42,128);assert(Lookup(1,42).generation);Life(3,1,42);Observed(2,1);assert(events.next==2&&observations.next==1);
 state=0;auto n=events.next.load();Life(3,1,42);assert(events.next==n);
}
''';(B/'bank.cpp').write_text(code)
cmd=['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(W/'renderer/base133/layers/01'),str(B/'bank.cpp'),'-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'bank-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];p=subprocess.run([str(B/'bank')],capture_output=True,text=True);(O/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
# Invariant: all original Vulkan forwarding calls remain byte-for-byte identical.
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];base='50623881';checks=[]
for path in W.glob('renderer/base133/layers/*/commands116.h'):
 old=subprocess.check_output(G+['show',base+':'+path.relative_to(W).as_posix()],text=True)
 assert re.findall(r'cb\.[^;]+;',old)==re.findall(r'cb\.[^;]+;',path.read_text());checks.append(path.relative_to(W).as_posix())
# Constant diagnostic-OFF control exercises the production recording methods at -O2.
constant=code[:code.index('int main()')].replace('return state;','return 0;')+'''extern "C" void off_record(){using namespace Blackbox116;Create(1,42,128);Life(3,1,42);Observed(2,1);uint64_t f=0;Use(1,42,3,f);}
''';(B/'off.cpp').write_text(constant);subprocess.run(['g++','-std=c++23','-O2','-I'+str(W/'renderer/base133/layers/01'),'-c',str(B/'off.cpp'),'-o',str(B/'off.o')],check=True)
d=subprocess.check_output(['objdump','-dr',str(B/'off.o')],text=True);(O/'constant-off.disassembly.txt').write_text(d);block=d.split('<off_record>:',1)[1].split('Disassembly of section',1)[0];assert not any(x in block for x in ['call','lock ','xchg'])
(O/'bank.json').write_text(json.dumps(dict(status='PASS_DIRECTED_RECORDING_AND_FORWARDING',adaptation='production recording prefix; VA include omitted; fatal protocol not executed',sanitizers='ASan/UBSan',forwarding_unchanged=checks,constant_off='production methods compile to no call/lock/xchg; controlled provider fixed zero',limits=['dynamic Switch OFF requires object branch analysis','no Vulkan-device execution','no R0 or console eligibility']),indent=2));print('PASS recording OFF/ON, unchanged forwarding, constant-OFF assembly')
