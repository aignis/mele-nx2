"""Bounded paired effective-provider contracts; no game or rendering."""
from pathlib import Path
import subprocess,json,hashlib,fcntl,re
import resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
P=Path;here=P(__file__).parent;root=P('/mnt/v/masseffect/me1-sw2');out=root/'out/night-20261201/hle-indexed-133';tmp=P('/tmp/me1-build/t1768');h=P('/home/icasula/e2-t1173-hle-indexed');eff=P('/home/icasula/e1-t1472-runtime-diagnostic');sr=P('/home/icasula/e2-t1476-compose125/runtime/switch/source')
def run(n,c,expected=0):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=120);(out/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==expected,(n,p.returncode,p.stderr[-2500:]);return p
s=(out/'shim.c').read_text().replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
s='extern long host_sh_call(unsigned long,unsigned long*);\n'+s
(tmp/'host-shim.c').write_text(s)
f=(h/'runtime/host/test_hle_indexed.c').read_text().split('extern unsigned long hle_test_comparisons;')[0]
f=f.replace('STUB(call_guest_cb)','').replace('STUB(me1_gnm_dispatch)','').replace('STUB(recomp_lookup_guest)','')
f+='\n#include "lift_sync.h"\n'
f+=r'''
static _Thread_local unsigned provider_calls,callback_calls;
static _Thread_local uint64_t provider_args[38];
int lift_savedata_hle(const char*n,const uint64_t*a,uint8_t*g,size_t z,uint64_t*r){
 if(!n || strncmp(n,"sceSaveData",11))return 0;
 provider_calls++;memcpy(provider_args,a,sizeof provider_args);*r=0x80020016u;
 if(a[5]<z && z-a[5]>=8)memcpy(g+a[5],r,8);return 1;
}
int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
extern unsigned hle_resolve133(const char*);
extern uint64_t hle_dispatch_index133(const char*,const uint64_t*,LiftHleResult*,unsigned);
static uint64_t invoke(const char*n,const uint64_t*a,LiftHleResult*r,unsigned on){
#if LIFT_HLE_INDEX133
 return hle_dispatch_index133(n,a,r,on?hle_resolve133(n):0);
#else
 (void)on;return hle_dispatch_frame(n,a,r);
#endif
}
void *recomp_lookup_guest(uint64_t rip){assert(rip==0x1234);return (void*)1;}
uint64_t call_guest_cb(void *fn,uint64_t base,uint64_t fs,uint64_t gsp,uint64_t x,uint64_t y,uint64_t z){
 (void)base;(void)fs;(void)gsp;(void)z;lift_sync_assert_unlocked();
 (void)fn;callback_calls++;uint64_t a[38]={0};a[5]=0x1000;LiftHleResult r={0};assert(invoke("strlen",a,&r,1)==5);
 const unsigned char*p=guest+x,*q=guest+y;return (uint64_t)(int64_t)((int)*p-(int)*q);
}
static void pair(const char*n,uint64_t d,uint64_t src,uint64_t count){
 uint8_t before[256],after[256];memcpy(before,guest+d,256);
 uint64_t a[38];for(unsigned i=0;i<38;i++)a[i]=0x1122000000000000ull+i;
 a[5]=d;a[4]=src;a[3]=count;a[2]=0;a[7]=0;
 uint64_t saved[38];memcpy(saved,a,sizeof a);LiftHleResult x={.value=7,.fp_set=8,.fp_bits=9},y=x;
 provider_calls=callback_calls=0;uint64_t u=invoke(n,a,&x,0);unsigned pc=provider_calls,cc=callback_calls;uint64_t pa[38];memcpy(pa,provider_args,sizeof pa);
 memcpy(after,guest+d,256);memcpy(guest+d,before,256);provider_calls=callback_calls=0;
 uint64_t v=invoke(n,a,&y,1);
 assert(u==v&&!memcmp(&x,&y,sizeof x)&&!memcmp(after,guest+d,256)&&!memcmp(saved,a,sizeof a));
 assert(pc==provider_calls&&cc==callback_calls&&(!pc||!memcmp(pa,provider_args,sizeof pa)));
}
static void *worker(void*arg){slot=(int)(uintptr_t)arg;uint64_t d=0x2000+slot*0x1000;
 for(int i=0;i<200;i++){
  pair("wcslen",d,0,0);pair("strcasecmp",d,0x1000,7);pair("strncpy",d,0x1000,8);
  pair("wcsncpy",d,0x1100,8);pair("wcscpy",d,0x1100,0);pair("strlen",d,0,0);pair("strcpy",d,0x1000,0);
  pair("scePthreadGetthreadid",d,0,0);pair("pthread_getthreadid_np",d,0,0);
  pair("sceSaveDataMount",d,0,0);pair("sceUnknownIndexedTest",d,0,0);pair("abs",d,0,0);
  pair("pthread_mutex_lock",0,0,0);pair("scePthreadMutexLock",0,0,0);pair("pthread_mutex_unlock",0,0,0);pair("scePthreadMutexUnlock",0,0,0);pair("wcsncpy",d,3584ull*1024*1024-1,8);
 }
 return 0;
}
int main(void){
 guest=mmap(NULL,3584ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 memcpy(guest+0x1000,"hello",6);uint16_t w[]={65,66,0};memcpy(guest+0x1100,w,sizeof w);
#if LIFT_HLE_INDEX133
 assert(hle_resolve133(NULL)==0&&hle_resolve133("sceUnknownIndexedTest")==0&&hle_resolve133("strlen-extra")==0);
 assert(hle_resolve133("strlen")==11&&hle_resolve133("pthread_getthreadid_np")==10);
#endif
 pthread_t t[8];for(int i=0;i<8;i++)assert(!pthread_create(t+i,0,worker,(void*)(uintptr_t)i));for(int i=0;i<8;i++)pthread_join(t[i],0);
#if defined(__aarch64__)
 uint64_t a[38]={0};a[5]=0x1900;a[4]=4;a[3]=1;a[2]=0x1234;memcpy(guest+0x1900,"dbca",4);LiftHleResult r={0};invoke("qsort",a,&r,1);assert(!memcmp(guest+0x1900,"abcd",4)&&callback_calls>0);
#endif
 puts("PASS paired 27200 contracts; args/results/guest-effects/provider-boundary; 8 threads; qsort callback reentry");return 0;
}
'''
(tmp/'fixture.c').write_text(f)
incs=['-I'+str(p) for p in [sr,root/'out/122-savedata-real/source',eff/'runtime/bare',eff/'runtime/switch/source',h/'runtime/bare',h/'runtime/switch/source',h/'out/codex-imports/final',h/'out/pd3-gen',h/'out/lift-gen']]
common=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE',*incs]
files=[eff/'runtime/switch/source/lift_sync.c',h/'runtime/bare/libm_shims.c',tmp/'host-shim.c',tmp/'fixture.c']
for mode in ['OFF','ON']:
 exe=tmp/('bank-'+mode);c=['aarch64-linux-gnu-gcc','-static',*common,'-DLIFT_HLE_INDEX133='+str(int(mode=='ON')),*files,'-lm','-Wl,--gc-sections','-o',exe]
 run('bank-build-'+mode,c)
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-'+mode,['qemu-aarch64-static',exe])
print('PASS QEMU OFF/ON')

# Final negative control mutates only the selected strlen predicate, not its oracle.
mut=(tmp/'host-shim.c').read_text().replace('(index==11 || (!index && str_eq(name, "strlen")))','(index==12 || (!index && str_eq(name, "strlen")))')
assert mut!=(tmp/'host-shim.c').read_text();(tmp/'mutant.c').write_text(mut)
c=['aarch64-linux-gnu-gcc','-static',*common,'-DLIFT_HLE_INDEX133=1',*[tmp/'mutant.c' if p==tmp/'host-shim.c' else p for p in files],'-lm','-Wl,--gc-sections','-o',tmp/'mutant']
run('mutant-build',c)
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);run('mutant-detected',['qemu-aarch64-static',tmp/'mutant'],-6)
# Host-only sanitizer adapter replaces inaccessible ARM counter instructions.
host=(tmp/'host-shim.c').read_text().replace('__asm__ volatile("mrs %0, cntfrq_el0" : "=r"(f));','f=1000000000;').replace('__asm__ volatile("mrs %0, cntvct_el0" : "=r"(c));','c=0;')
(tmp/'native-shim.c').write_text(host)
for mode,sanitize in [('ASan','address'),('UBSan','undefined')]:
 c=['gcc',*common,'-DLIFT_HLE_INDEX133=1','-fsanitize='+sanitize,'-fno-sanitize-recover=all','-fno-omit-frame-pointer',*[tmp/'native-shim.c' if p==tmp/'host-shim.c' else p for p in files],'-lm','-Wl,--gc-sections','-o',tmp/mode]
 run('build-'+mode,c);run(mode,[tmp/mode])
print('PASS negative mutation, ASan/UBSan provider contracts')
