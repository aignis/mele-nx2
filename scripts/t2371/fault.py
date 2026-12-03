"""Observe precise guest operand faults using real emitted bank bodies."""
from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2371-fp-flags');B=Path('/tmp/me1-build/t2371-bank')
src=r'''#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <signal.h>
#include <setjmp.h>
#include <ucontext.h>
#include <sys/mman.h>
#include <string.h>
uint64_t vin[4],vout[4],state[16],host_sp,which_case,raw_nzcv,vecall[64],fpstatus[2];unsigned char ctx[832];
static sigjmp_buf jump;static uint64_t captured;
extern void run_case(void);
static void handler(int s,siginfo_t*i,void*v){
 ucontext_t*u=v;
#ifdef __aarch64__
 uint64_t n=u->uc_mcontext.pstate>>28;
 captured=((n>>3)&1)*128+((n>>2)&1)*64+(!(n&2))+((n&1)*2048)+ctx[0x9c]*4+ctx[0x9d]*16;
#else
 captured=u->uc_mcontext.gregs[REG_EFL]&0x8d5;
#endif
 siglongjmp(jump,1);
}
int main(int argc,char**argv){
 struct sigaction sa={.sa_sigaction=handler,.sa_flags=SA_SIGINFO};sigemptyset(&sa.sa_mask);sigaction(SIGSEGV,&sa,0);
 void*bad=mmap(0,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 unsigned char*stack=mmap(0,65536,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 uint64_t ds[]={0,0x8000000000000000ull,0x3ff0000000000000ull,0xbff0000000000000ull,0x7ff0000000000000ull,0xfff0000000000000ull,0x7ff8000000000001ull,0x7ff0000000000001ull};
 uint32_t ss[]={0,0x80000000,0x3f800000,0xbf800000,0x7f800000,0xff800000,0x7fc00001,0x7f800001};
 FILE*f=fopen(argv[1],"wb");
 for(unsigned op=0;op<16;op++)for(unsigned n=0;n<8;n++){
 memset(ctx,0,sizeof(ctx));memset(state,0,sizeof(state));state[4]=(uintptr_t)stack+64000;state[7]=(uintptr_t)bad;
 which_case=op*11+7;vin[0]=(op%4>=2)?ds[n]:ss[n];vin[2]=0;captured=~0ull;
 if(!sigsetjmp(jump,1)){run_case();return 5;}
 fwrite(&captured,8,1,f);
 }fclose(f);return 0;
}
'''
(B/'fault.c').write_text(src)
commands=[]
for mode in ['native','off','on']:
 cmd=(['gcc','-O2','-no-pie'] if mode=='native' else ['aarch64-linux-gnu-gcc','-static','-O2','-march=armv8.5-a+rcpc+flagm'])+[str(B/'fault.c'),str(B/(mode+'.S')),'-o',str(B/('fault-'+mode))]
 subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
 cmd=([str(B/('fault-'+mode))] if mode=='native' else ['qemu-aarch64-static','-cpu','max',str(B/('fault-'+mode))])+[str(O/('fault-'+mode+'.bin'))]
 subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
assert (O/'fault-off.bin').read_bytes()==(O/'fault-on.bin').read_bytes()==(O/'fault-native.bin').read_bytes()
(O/'fault-result.json').write_text(json.dumps(dict(status='PASS',samples_per_mode=128,commands=commands,scope='SIGSEGV on operand before comparison, and subsequent memory read before nominal killing ADD; guest flags at fault via x86 ucontext / AArch64 pstate + context PF/AF',outputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.glob('fault-*.bin')}),indent=2)+'\n')
print('PASS 128 precise fault observations per mode')
