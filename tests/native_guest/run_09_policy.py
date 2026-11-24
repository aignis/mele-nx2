#!/usr/bin/env python3
"""Extract actual native Switch policy and compare with the real 09 role binder.
Mock masks include a current core different from the 09 guest role. The donor
current-core policy is the negative control. No Horizon execution is claimed.
"""
from pathlib import Path
import hashlib,json,resource,subprocess,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def block(source):
    a=source.index('#ifdef __SWITCH__',source.index('void me1_threads_init('))
    b=source.index('#else',a)
    return source[a+len('#ifdef __SWITCH__'):b]
current=(r/'runtime/switch/source/lift_threads.c').read_text()
donor=subprocess.check_output(['git','show','ac24d72a:runtime/switch/source/lift_threads.c'],cwd=r,text=True)
base=(r/'tests/e1_b5/affinity.c').read_text().replace('int main(){','int b5_affinity_main(){')
fixture=r"""
#include <stdlib.h>
#define NATIVE_STACK_SIZE (4u*1024u*1024u)
static uint32_t native_core_mask,native_core_next;
static int native_enabled=1;
/* ACTUAL_SELECTION */
static void native_policy_init(void) { /* ACTUAL_POLICY */ }
int main(void) {
 b5_affinity_main();
 const uint64_t masks[]={7,5,64,1};
 for(unsigned i=0;i<4;i++) {
  allowed=masks[i];mask=UINT64_C(1)<<(63-__builtin_clzll(allowed));
  fail_info=fail_set=fail_before=fail_after=fail_priority=0;mask_calls=0;role=0;
  native_policy_init();
  lift_2c0_bind("guest-native",1);Lift2c0Snapshot s;lift_2c0_snapshot(&s);
  assert(native_core_mask==s.roles[0].chosen && native_core_mask==s.roles[0].after);
  assert(native_core_next<32 && native_core_mask==(1u<<native_core_next));
  lift_2c0_bind("audio",0);lift_2c0_snapshot(&s);
  if(__builtin_popcountll(allowed)>1)assert(!(native_core_mask&s.roles[3].after));
 }
 allowed=7;mask=7;fail_info=5;if(!setjmp(fatal_jump)){native_policy_init();assert(0);}assert(!native_core_mask);
 fail_info=0;allowed=0;if(!setjmp(fatal_jump)){native_policy_init();assert(0);}assert(!native_core_mask);
 allowed=UINT64_C(1)<<40;if(!setjmp(fatal_jump)){native_policy_init();assert(0);}assert(!native_core_mask);
 puts("NATIVE_09_ROLE_POLICY_MASKS_AND_ERRORS_PASS");
}
"""
results=[]
for label,source,expected in [('current',current,0),('donor-current-core',donor,-6)]:
    src=o/(label+'.c');src.write_text(base+'\n'+fixture.replace('/* ACTUAL_POLICY */',block(source)).replace('/* ACTUAL_SELECTION */',current[current.index('static uint32_t native_select_mask'):current.index('static int native_verify_affinity')]))
    exe=o/label
    cmd=['gcc','-std=gnu11','-O2','-pthread','-DLIFT_2C0_TEST','-I'+str(r/'tests/e1_b5/affinity_mock'),'-I'+str(r/'runtime/switch/source'),str(src),str(r/'runtime/switch/source/lift_2c0.c'),'-Wl,--wrap=abort','-o',str(exe)]
    q=subprocess.run(cmd,capture_output=True,text=True);(o/(label+'.build.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
    q=subprocess.run([str(exe)],capture_output=True,text=True,timeout=15);(o/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==expected,(label,q.returncode,q.stdout,q.stderr)
    results.append(dict(name=label,returncode=q.returncode,expected=expected,command=cmd,policy_sha256=hashlib.sha256(block(source).encode()).hexdigest()))
    print(label,'PASS',q.returncode,flush=True)
(o/'results.json').write_text(json.dumps(dict(scope='Actual Switch policy block + real 09 role provider, mocked SVC masks; no Horizon execution',results=results),indent=2)+'\n')
