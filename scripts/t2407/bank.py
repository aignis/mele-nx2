"""Directed native guest bytes versus exact restored ARM access sequences and worker handshake."""
from pathlib import Path
import json,subprocess,hashlib,sys
from prepare import prepare,OUT,ROOT
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
B=Path('/tmp/me1-build/t2407-bank');B.mkdir(parents=True,exist_ok=True)
r=prepare();arm=['.text'];native=['.text'];protos=[]
for i,row in enumerate(r['sites']):
 name='site%d'%i;protos.append('extern unsigned '+name+'(void*,unsigned);')
 # Preserve host ABI; the tested access sequence is copied without edits.
 arm+=['.global '+name,name+':','stp x28,x19,[sp,#-16]!','mov x28,xzr','mov x16,x0','mov w17,#1','mov w19,w1',row['sequence'],'ldr w0,[x0]','ldp x28,x19,[sp],#16','ret']
 base='r14' if '[R14+' in row['before'] else ('rbx' if '[RBX+' in row['before'] else 'rdi')
 native+=['.global '+name,name+':','push %rbx','push %r14','mov %rdi,%rdx','lea -%d(%%rdi),%%%s'%(row['offset'],base),'mov %esi,%eax','.byte '+','.join('0x'+row['guest_hex'][j:j+2] for j in range(0,len(row['guest_hex']),2)),'mov (%rdx),%eax','pop %r14','pop %rbx','ret']
for code in (arm,native):code.append('.section .note.GNU-stack,"",%progbits')
# Native GNU as uses @progbits.
native[-1]='.section .note.GNU-stack,"",@progbits'
(B/'arm.S').write_text('\n'.join(arm)+'\n');(B/'native.S').write_text('\n'.join(native)+'\n')
c=r'''
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
PROTOS
static unsigned (*sites[])(void*,unsigned)={SITES};
static _Alignas(64) unsigned char storage[192];
static _Atomic unsigned ack;
static unsigned payload, result, pub, obs, startobs;
#define N 3000
static void *worker(void *unused){
 for(unsigned n=1;n<=N;n++){
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n-1){}
  while(!sites[startobs](storage+28,0)){}
  if(payload!=n) abort();
  result=payload^0x5a5a1234;
  sites[pub](storage+32,1);
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n){}
 }
 return 0;
}
int main(void){
 unsigned tests=0;
 for(unsigned i=0;i<15;i++)for(unsigned align=0;align<32;align++)for(unsigned k=0;k<4;k++){
  unsigned char data[160];memset(data,0xa5,sizeof data);unsigned v=(unsigned[]){0,1,0x80000000,0xffffffff}[k];memcpy(data+64+align,&v,4);
  unsigned got=sites[i](data+64+align,v);
  unsigned expected=(i==0||i==3||i==8||i==14)?1:v;
  unsigned actual;memcpy(&actual,data+64+align,4);if(got!=expected||actual!=expected)abort();
  for(unsigned j=0;j<160;j++)if((j<64+align||j>=68+align)&&data[j]!=0xa5)abort();
  tests++;
 }
 unsigned pubs[]={0,3,8},reads[]={1,2,4,5,9,10},starts[]={6,11,12,13},dones[]={7,14};
 unsigned handshakes=0;
 for(unsigned p=0;p<3;p++)for(unsigned o=0;o<6;o++){
  memset(storage,0,sizeof storage);atomic_store(&ack,0);pub=dones[o%2];obs=reads[o];startobs=starts[o%4];pthread_t t;if(pthread_create(&t,0,worker,0))abort();
  for(unsigned n=1;n<=N;n++){
   payload=n;sites[pubs[p]](storage+28,1);
   while(!sites[obs](storage+32,0)){}
   if(result!=(n^0x5a5a1234))abort();
   unsigned zero=0;memcpy(storage+28,&zero,4);memcpy(storage+32,&zero,4);
   atomic_store_explicit(&ack,n,memory_order_release);handshakes++;
  }
  pthread_join(t,0);
 }
 printf("PASS sites=15 states=%u worker_handshakes=%u\n",tests,handshakes);
}
'''.replace('PROTOS','\n'.join(protos)).replace('SITES',','.join('site%d'%i for i in range(15)))
# ack must separate reuse and next publication: worker ack wait alone permits skipping reset;
# payload protocol uses the next generation flag only after worker has consumed completion.
c=c.replace('while(atomic_load_explicit(&ack,memory_order_acquire)!=n-1){}','while(atomic_load_explicit(&ack,memory_order_acquire)!=n-1){}')
(B/'bank.c').write_text(c);results=[]
for mode,cc in [('native','gcc'),('arm','aarch64-linux-gnu-gcc')]:
 cmd=[cc,'-static','-O2','-pthread',str(B/'bank.c'),str(B/(mode+'.S')),'-o',str(B/mode)]
 if mode=='arm':cmd+=['-march=armv8.4-a+rcpc']
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 command=[str(B/mode)] if mode=='native' else ['qemu-aarch64-static','-cpu','max',str(B/mode)]
 p=subprocess.run(command,capture_output=True,text=True,timeout=60);assert p.returncode==0,(mode,p.returncode,p.stderr)
 results.append(dict(mode=mode,command=command,compile=cmd,stdout=p.stdout,binary_sha256=sha(B/mode)))
assert results[0]['stdout']==results[1]['stdout']
for name in ['bank.c','arm.S','native.S']:(OUT/name).write_bytes((B/name).read_bytes())
(OUT/'bank.json').write_text(json.dumps(dict(status='PASS',results=results,sources={n:sha(B/n) for n in ['bank.c','arm.S','native.S']},limits=['Exact memory access excerpts only; full flag/helper preservation proven by source identity','QEMU functional coverage does not demonstrate physical weak-memory behavior','No Thor, performance acceptance or closure of 4.2']),indent=2)+'\n');print(results[0]['stdout'])
