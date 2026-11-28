"""Exercise production main startup failure persistence and lift_2c0 ABI under QEMU."""
from pathlib import Path
import subprocess,json
r=Path(__file__).resolve().parents[2];o=r/'out/recipe-tests';o.mkdir(parents=True,exist_ok=True)
s=(r/'runtime/switch/source/lift_threads.c').read_text()
a=s.index('static int native_main_failed');b=s.index('\n#ifdef LIFT_WG_ENABLED',a)
body=s[a:b].replace('#endif\n\nint me1_native_main_start','#endif\n\nint me1_native_main_start')
# Include matching opening conditional for the extracted production helper.
body='#ifdef __SWITCH__\n'+body
preamble=r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "lift_2c0.h"
#include "lift_affinity_policy.h"
typedef unsigned Result;
#define CUR_THREAD_HANDLE 1
static uint64_t native_authorized_mask=0x3f;
static unsigned native_core_mask=15,native_core_next,g_main_os_handle;
static int native_enabled=1,thread_lock,mode,calls;
typedef struct {unsigned handle;} Thread;
static Thread self={9};
static char persisted[512];
void lift_session_log_line(const char *s){snprintf(persisted,sizeof persisted,"%s",s);calls++;}
static int svcGetThreadCoreMask(int32_t *ideal,uint64_t *mask,int h){*ideal=0;*mask=15;return mode==5?99:0;}
static int svcGetCurrentProcessorNumber(void){return 0;}
static Thread *threadGetSelf(void){return &self;}
static int svcSetThreadPriority(int h,int p){return mode==2?42:0;}
static int svcSetThreadCoreMask(int h,int p,uint64_t m){assert(m==15);return mode==3?43:0;}
static void me1_threads_activate_main(void){}
static void lift_mutex_lock(int *p){}
static void lift_mutex_unlock(int *p){}
void lift_2c0_bind(const char *s,int guest){}
static int native_verify_affinity(int a,int b,int c){return mode>=4?-1:0;}
"""
post=r"""
int main(void){
 assert(LIFT_2C0_ROLES==6);
 assert(sizeof(Lift2c0Snapshot)==8+6*sizeof(Lift2c0Record));
 const char *reasons[]={"","no_selected_core","priority","set_core_mask","verify_affinity","verify_affinity"};
 for(mode=0;mode<6;mode++){
  calls=0;persisted[0]=0;native_core_mask=mode==1?0:15;
  int rc=me1_native_main_start();
  assert(rc==(mode?-1:0));assert(calls==(mode?1:0));
  if(mode){assert(strstr(persisted,"LIFT_NATIVE_MAIN_FAILED"));assert(strstr(persisted,reasons[mode]));assert(strstr(persisted,"authorized=0x3f"));assert(strstr(persisted,"applied=0xf"));}
 }
 puts("STARTUP_LOG_PASS success + four failure reasons + query failure; lift_2c0 six roles ABI PASS");
}
"""
(o/'startup.c').write_text(preamble+body+post)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-D__SWITCH__','-DLIFT_T73_SIX_CORE','-I'+str(r/'runtime/switch/source'),str(o/'startup.c'),'-o',str(o/'startup')]
x=subprocess.run(cmd,capture_output=True,text=True);(o/'build.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
x=subprocess.run(['qemu-aarch64-static',str(o/'startup')],capture_output=True,text=True,timeout=15);(o/'startup.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
(o/'startup.json').write_text(json.dumps(dict(command=cmd,rc=x.returncode,stdout=x.stdout),indent=2));print(x.stdout)
