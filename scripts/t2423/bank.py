"""Exact F3 access templates, crossing guards and audio publication protocols."""
from pathlib import Path
import hashlib,json,subprocess,re
from prepare import prepare,OUT
B=Path('/tmp/me1-build/t2423-bank');B.mkdir(parents=True,exist_ok=True);r=prepare();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
arm=['.text'];native=['.text'];protos=[]
for i,row in enumerate(r['sites']):
 name='site%d'%i;protos.append('extern unsigned long '+name+'(void*,unsigned long);');op=row['ordinary'];reg=re.search(r'[wx]\d+',op)[0];store=row['role']=='publish';width=row['width']
 arm+=['.global '+name,name+':','stp x28,x19,[sp,#-48]!','stp x21,x15,[sp,#16]','str x23,[sp,#32]','mov x28,xzr','mov x16,x0']
 if store:arm+=['mov '+reg+', '+('w1' if reg.startswith('w') else 'x1')]
 if i<3:arm+=['mov w17,#1']
 arm += [row['sequence']]
 arm += [('mov w0,'+reg if reg.startswith('w') else 'mov x0,'+reg) if not store else 'mov x0,#0','ldr x23,[sp,#32]','ldp x21,x15,[sp,#16]','ldp x28,x19,[sp],#48','ret']
 native+=['.global '+name,name+':']
 if store:
  native += [('movl $1,(%rdi)' if i<3 else ('movb %sil,(%rdi)' if width==1 else 'movq %rsi,(%rdi)')),'xor %eax,%eax']
 else:native += [('movzbl (%rdi),%eax' if width==1 else ('movl (%rdi),%eax' if width==4 else 'movq (%rdi),%rax'))]
 native+=['ret']
arm+=['.section .note.GNU-stack,"",%progbits'];native+=['.section .note.GNU-stack,"",@progbits']
c=r'''
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
PROTOS
static unsigned long (*sites[])(void*,unsigned long)={SITES};
static unsigned widths[]={4,4,4,4,4,4,1,1,8,8,8};
static _Alignas(64) unsigned char field[64];
static _Atomic unsigned ack;
static unsigned payload,writer,reader;
static void *producer(void *unused){
 for(unsigned n=1;n<=1000;n++){
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n-1){}
  payload=n^0x5a5a1234;
  sites[writer](field,writer<3?1:(writer==6?(n%255+1):n));
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n){}
 }
 return 0;
}
int main(void){
 unsigned states=0,cycles=0;
 for(unsigned i=0;i<11;i++)for(unsigned a=0;a<32;a++)for(unsigned k=0;k<4;k++){
  unsigned char data[160],expected[160];memset(data,0xa5,sizeof data);unsigned long v=(unsigned long[]){0,1,0x80000000ul,0xfffffffffffffffful}[k];memcpy(data+64+a,&v,widths[i]);memcpy(expected,data,160);
  unsigned long result=sites[i](data+64+a,v);
  if(i<3||i==6||i==8||i==9){unsigned long want=i<3?1:v;memcpy(expected+64+a,&want,widths[i]);}
  else{unsigned long want=0;memcpy(&want,&v,widths[i]);if(result!=want)abort();}
  if(memcmp(data,expected,160))abort();states++;
 }
 unsigned writers[]={0,1,2,6,8,9},readers[]={3,4,5,7,10};
 for(unsigned wi=0;wi<6;wi++)for(unsigned ri=0;ri<5;ri++){
  writer=writers[wi];reader=readers[ri];if(widths[writer]!=widths[reader])continue;
  memset(field,0,sizeof field);atomic_store(&ack,0);
  pthread_t t;if(pthread_create(&t,0,producer,0))abort();
  for(unsigned n=1;n<=1000;n++){
   unsigned long expected=writer<3?1:(writer==6?(n%255+1):n),observed;
   do{observed=sites[reader](field,0);}while(observed==0);
   if(observed!=expected||payload!=(n^0x5a5a1234))abort();
   memset(field,0,sizeof field);atomic_store_explicit(&ack,n,memory_order_release);cycles++;
  }
  pthread_join(t,0);
 }
 printf("PASS sites=11 states=%u stop_control_sample_cycles=%u\n",states,cycles);
}
'''.replace('PROTOS','\n'.join(protos)).replace('SITES',','.join('site%d'%i for i in range(11)))
for name,data in [('arm.S','\n'.join(arm)+'\n'),('native.S','\n'.join(native)+'\n'),('bank.c',c)]:
 (B/name).write_text(data);(OUT/name).write_text(data)
rows=[]
for mode,cc in [('native','gcc'),('arm','aarch64-linux-gnu-gcc')]:
 cmd=[cc,'-static','-O2','-pthread',str(B/'bank.c'),str(B/(mode+'.S')),'-o',str(B/mode)]
 if mode=='arm':cmd+=['-march=armv8.4-a+rcpc+lse','-mno-outline-atomics']
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 command=[str(B/mode)] if mode=='native' else ['qemu-aarch64-static','-cpu','max',str(B/mode)]
 p=subprocess.run(command,capture_output=True,text=True,timeout=60);assert p.returncode==0,(mode,p.stderr)
 rows.append(dict(mode=mode,command=command,compile=cmd,stdout=p.stdout,binary_sha256=sha(B/mode)))
assert rows[0]['stdout']==rows[1]['stdout']
(OUT/'bank.json').write_text(json.dumps(dict(status='PASS',results=rows,sources={n:sha(B/n) for n in ['bank.c','arm.S','native.S']},script_sha256=sha(__file__),scope='Exact F3 ARM memory-access templates versus equivalent native x86 MOV accesses. 32 byte offsets including crossing16, all 11 sites, 4 values; full-block equality separately preserves original CMP/ADD flag effects. 9 stop pairs, 1 control pair, 2 sample publication pairs; acknowledge gates reuse. Functional QEMU only, not physical weak-memory proof or complete audio subsystem execution.'),indent=2)+'\n');print(rows[0]['stdout'])
