#!/usr/bin/env python3
"""Test the actual Switch selection/init/readback code with adversarial SVC masks."""
from pathlib import Path
import subprocess,sys,json
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False)
s=(r/'runtime/switch/source/lift_threads.c').read_text()
a=s.index('static uint32_t native_select_mask');b=s.index('\n#endif',a)
helpers=s[a:b]
a=s.index('#ifdef __SWITCH__',s.index('void me1_threads_init('));depth=0;b=None;offset=a
for line in s[a:].splitlines(keepends=True):
 directive=line.strip()
 if directive.startswith(('#if ', '#ifdef ', '#ifndef ')):depth+=1
 elif directive=='#endif':depth-=1
 elif directive=='#else' and depth==1:b=offset;break
 offset+=len(line)
assert b is not None
policy=s[a+len('#ifdef __SWITCH__'):b]
base='#include \"lift_affinity_policy.h\"\n'+(r/'tests/e1_b5/affinity.c').read_text().replace('int main(){','int b5_affinity_main(){')
fixture=r"""
static uint32_t native_core_mask,native_core_next;
static uint64_t native_authorized_mask;
static int native_enabled=1, bad_tid,readback_mismatch;
#define NATIVE_STACK_SIZE (4u*1024u*1024u)
Result svcGetThreadId(u64 *out,Handle h){assert(h==CUR_THREAD_HANDLE);*out=bad_tid?0:123;return 0;}
/* HELPERS */
static void policy(void){ /* POLICY */ }
int main(void){
 if(CORES!=4)b5_affinity_main();
 const uint64_t masks[]={63,0x15f,7,5,64,1,0,0x80000001u,UINT64_C(1)<<40};
 for(unsigned i=0;i<sizeof(masks)/sizeof(masks[0]);i++){
  allowed=masks[i];mask=allowed?allowed:1;fail_info=fail_set=fail_before=fail_after=fail_priority=0;mask_calls=0;
  uint32_t expected=0;unsigned left=CORES;
  if(allowed<=UINT32_MAX)for(unsigned k=0;k<32&&left;k++)if(allowed&(UINT64_C(1)<<k)){expected|=1u<<k;--left;}
  if(left || (CORES==4&&!lift_affinity_six_available(allowed)))expected=0;
  int jumped=setjmp(fatal_jump);if(!jumped)policy();
  assert(!!jumped==!expected);assert(native_core_mask==expected);
  if(expected){
   int first=__builtin_ctz(expected);mask=CORES==4?allowed:1ull<<first;mask_calls=0;
   assert(!native_verify_affinity(-1,first,0));
   mask=expected^(1ull<<first);if(!mask)mask=2ull<<first;mask_calls=0;
   assert(native_verify_affinity(0,first,9));
   mask=CORES==4?allowed:1ull<<first;bad_tid=1;assert(native_verify_affinity(0,first,9));bad_tid=0;
   fail_after=8;mask_calls=1;assert(native_verify_affinity(0,first,9));fail_after=0;
  }
 }
 allowed=7;fail_info=5;if(!setjmp(fatal_jump)){policy();assert(0);}assert(!native_core_mask);
 puts("SWITCH_EFFECTIVE_MASK_AND_AFFINITY_READBACK_PASS");
}
"""
results=[]
for cores in [1,2,4]:
 source=o/('policy'+str(cores)+'.c');source.write_text(base+'\n'+fixture.replace('/* HELPERS */',helpers).replace('/* POLICY */',policy))
 exe=source.with_suffix('');cmd=['gcc','-O2','-pthread','-DCORES='+str(cores),'-DLIFT_2C0_TEST','-I'+str(r/'tests/e1_b5/affinity_mock'),'-I'+str(r/'runtime/switch/source'),str(source),str(r/'runtime/switch/source/lift_2c0.c'),'-Wl,--wrap=abort','-o',str(exe)]
 if cores in [2,4]:cmd.insert(1,'-DLIFT_NATIVE_2CORE')
 if cores==4:cmd.insert(1,'-DLIFT_T73_SIX_CORE')
 q=subprocess.run(cmd,capture_output=True,text=True);(o/(exe.name+'-build.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
 q=subprocess.run([str(exe)],capture_output=True,text=True,timeout=20);(o/(exe.name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(q.returncode,q.stderr)
 results.append(dict(cores=cores,command=cmd,returncode=q.returncode));print(cores,'PASS')
(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
