
from pathlib import Path
import subprocess,sys,json,hashlib
p=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
commands=[]
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,cwd=p,capture_output=True,text=True)
 (out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,flush=True)
 assert r.returncode==0,(r.stdout+r.stderr)[-3000:]
 return r.stdout
pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
s=(p/'runtime/bare/gnm/gnm_driver.c').read_text();enum=s[s.index('enum {'):s.index('#define MARKER_PUSH')]
gok=s[s.index('static inline int gok'):s.index('static uint32_t *nop')]
body=s[s.index('static void put_label'):s.index('/* Full frame capture')]
header='''#define GNM_GUEST_SIZE 8192u
static _Alignas(16) uint8_t guest[8192];
static uint64_t st_labels,st_bad,st_draws,st_dispatches,st_label_split;
#include "label_access.h"
static uint64_t clock_value(void);
#define GNM_HOST_TEST_CLOCK clock_value
static void me1_log(const char *s,uint64_t v){}
'''+enum+gok+body
lock=s[s.index('#include "../hle_service_locks.h"'):s.index('extern uint8_t guest[];')].replace('../hle_service_locks.h','hle_service_locks.h')
(out/'gnm_under_test.h').write_text(lock+header)
run(['g++','-O2','-std=c++20','-pthread',p/'tests/e1_b2_b3/pairs.cpp','-o',out/'pairs'],'pairs-build')
run(['timeout','120',out/'pairs'],'pairs-run')
run(['gcc','-O2','-std=gnu11','-pthread','-fno-strict-aliasing','-I'+str(p/'runtime/bare'),'-I'+str(p/'runtime/switch/source'),'-I'+str(out),p/'runtime/switch/source/lift_sync.c',p/'tests/e1_b2_b3/labels.c','-o',out/'labels'],'labels-build')
run(['timeout','120',out/'labels'],'labels-run')
flags=['-D__SWITCH__','-I/opt/devkitpro/libounce/include','-I'+str(p/'runtime/switch/source'),'-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-fPIE','-ffunction-sections','-fdata-sections','-I'+str(p/'runtime/bare')]
for label,extra in [('dispatch-cache',['-DLIFT_INDIRECT_CACHE']),('dispatch-stats',['-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_STATS']),('dispatch-off',[])]:
 run([pre+'gcc',*flags,*extra,'-c',p/'runtime/bare/dispatch_guest.S','-o',out/(label+'.o')],label)
# Same CNTVCT->CNTPCT source substitution as the official Switch recipe.
s=s.replace('cntvct_el0','cntpct_el0');(out/'gnm_driver_switch.c').write_text(s)
run([pre+'gcc',*flags,'-D__SWITCH__','-fno-strict-aliasing','-I'+str(p/'runtime/bare/gnm'),'-c',out/'gnm_driver_switch.c','-o',out/'gnm.o'],'gnm-switch')
run([pre+'gcc',*flags,'-D__SWITCH__','-fno-strict-aliasing','-I'+str(p/'runtime/switch/source'),'-c',p/'runtime/switch/source/lift_pm4_queue.c','-o',out/'pm4.o'],'pm4-switch')
run(['gcc','-O2','-pthread','-DLIFT_PM4_TEST','-fno-strict-aliasing','-I'+str(p/'runtime/bare'),'-I'+str(p/'runtime/switch/source'),p/'runtime/switch/test/test_pm4_queue.c',p/'runtime/switch/source/lift_pm4_queue.c','-o',out/'pm4-host'],'pm4-host-build')
run([out/'pm4-host'],'pm4-host-run')
# Sanitized label run exercises real extracted production helpers/functions too.
run(['clang-19','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-strict-aliasing','-I'+str(p/'runtime/bare'),'-I'+str(p/'runtime/switch/source'),'-I'+str(out),p/'runtime/switch/source/lift_sync.c',p/'tests/e1_b2_b3/labels.c','-o',out/'labels-san'],'labels-san-build')
run(['timeout','120',out/'labels-san'],'labels-san-run')
(out/'tls_probe.c').write_text('__thread unsigned char cache[65536]; void *probe(void){return cache;}')
run([pre+'gcc',*flags,'-c',out/'tls_probe.c','-o',out/'tls-probe.o'],'tls-probe')
lib=Path('/opt/devkitpro/libounce/lib/libounce.a')
for member in ['readtp.o','thread.o']:
 r=subprocess.run([pre+'ar','p',str(lib),member],capture_output=True,check=True);(out/member).write_bytes(r.stdout)
 run([pre+'objdump','-dr',out/member],member+'-disassembly')
objects=[out/(x+'.o') for x in ['dispatch-cache','dispatch-stats','dispatch-off','gnm','pm4','tls-probe','readtp']]
run([pre+'ar','rcs',out/'audit.a',*objects],'audit-archive')
run(['python3',p/'scripts/t8b_audit_switch_tls.py',out/'audit.a',out/'isa.json','--require-clean'],'isa')
for name in ['dispatch-cache','gnm','pm4','tls-probe']:
 run([pre+'objdump','-dr',out/(name+'.o')],name+'-disassembly')
(out/'hashes.json').write_text(json.dumps({str(o):hashlib.sha256(o.read_bytes()).hexdigest() for o in [*objects,lib,p/'runtime/bare/dispatch_guest.S',p/'runtime/bare/gnm/gnm_driver.c',p/'runtime/bare/label_access.h',p/'runtime/switch/source/lift_pm4_queue.c']},indent=2))
