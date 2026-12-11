"""Validate byte-identical OFF text and live route-counter accounting in QEMU."""
from pathlib import Path
import subprocess,os,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2819');B=Path('/tmp/me1-build/t2819-validate');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
for n in ['bank.c','registers.S']:(B/n).write_bytes(subprocess.check_output([*G,'show','e1/t2806-nzcv-spill:scripts/t2806/'+n]))
with (B/'bank.c').open('a') as f:f.write('\nconst char *me1_name_for(uint64_t s){return "fixture";}\n')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);assert p.returncode==0,(cmd,p.stderr,p.stdout);return p.stdout+p.stderr
run(['aarch64-linux-gnu-gcc','-O2','-falign-functions=16','-pthread','-I'+str(W/'runtime/bare'),'-I'+str(W/'runtime/switch/source'),'-c',O/'bridge.S','-o',B/'off-bridge.o'])
for path,target in [(B/'off-bridge.o',B/'off.text'),(Path('/mnt/v/masseffect/me1-sw2/out/t2806/baseline-native.o'),B/'baseline.text')]:run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',path,target])
assert (B/'off.text').read_bytes()==(B/'baseline.text').read_bytes()
s=(B/'bank.c').read_text()+r'''
extern struct Row {uint64_t key,name,n[3],wall[3],cpu[3];} t2819_rows[8192];
extern uint64_t t2819_overflow,t2819_completed;
#include <stdlib.h>
__attribute__((destructor)) static void check_routes(void){
 uint64_t n[3]={0};for(unsigned i=0;i<8192;i++)for(unsigned j=0;j<3;j++)n[j]+=t2819_rows[i].n[j];
 assert(!t2819_overflow);assert(n[0]+n[1]+n[2]==t2819_completed);
 const char *v=getenv("ME1_BRIDGE_DIAG");if(v&&v[0]=='1'){assert(n[0]&&n[1]&&n[2]);}else assert(!t2819_completed);
 printf("ROUTE_COUNTS fast=%llu reject=%llu fallback=%llu overflow=%llu\n",(unsigned long long)n[0],(unsigned long long)n[1],(unsigned long long)n[2],(unsigned long long)t2819_overflow);
}
'''
(B/'counter-bank.c').write_text(s)
run(['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-DT2819_DIAG','-I'+str(W/'runtime/bare'),B/'counter-bank.c',B/'registers.S',O/'bridge.S',W/'runtime/bare/guest_context.S',W/'scripts/t2819/probe.c','-o',B/'counter-bank'])
logs={}
for mode in ['default','enabled']:
 env=dict(os.environ);env.pop('ME1_BRIDGE_DIAG',None)
 if mode=='enabled':env['ME1_BRIDGE_DIAG']='1'
 p=subprocess.run(['qemu-aarch64-static',str(B/'counter-bank')],env=env,capture_output=True,text=True,timeout=90);(O/(mode+'-counter-test.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr;logs[mode]=p.stdout
(O/'validation.json').write_text(json.dumps(dict(status='PASS_DIRECTED',OFF_text_equal=True,text_sha256=sha(B/'off.text'),counter_checks=logs,limits=['Thor adapters; not Horizon execution.','Main native thread counts only; child threads exercised for ABI but excluded from aggregation.']),indent=2))
print('PASS_OFF_TEXT_IDENTITY_DEFAULT_ZERO_THREE_ROUTES_ACCOUNTED')
