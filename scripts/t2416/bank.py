"""Exact access excerpts: native guest bytes versus F3 ARM; zero precedes gated later cleanup."""
from pathlib import Path
import hashlib,json,subprocess,re
from prepare import prepare,OUT
B=Path('/tmp/me1-build/t2416-bank');B.mkdir(parents=True,exist_ok=True);r=prepare();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
arm=['.text'];native=['.text'];protos=[]
for i,row in enumerate(r['sites']):
 name='site%d'%i;protos.append('extern unsigned '+name+'(void*);');reg=re.search(r'ldr (w\d+),',row['ordinary'])[1]
 arm+=['.global '+name,name+':','stp x28,x19,[sp,#-32]!','stp x21,x15,[sp,#16]','mov x28,xzr','mov x16,x0',row['sequence'],'mov w0,'+reg,'ldp x21,x15,[sp,#16]','ldp x28,x19,[sp],#32','ret']
 base='r14' if '[R14+' in row['before'] else ('rbx' if '[RBX+' in row['before'] else 'rdi')
 native+=['.global '+name,name+':','push %rbx','push %r14','push %r15','mov %rdi,%rdx','lea -%d(%%rdi),%%%s'%(row['offset'],base),'.byte '+','.join('0x'+row['guest_hex'][j:j+2] for j in range(0,len(row['guest_hex']),2)),('mov (%rdx),%eax' if 'CMP' in row['before'].splitlines()[0] else ('mov %r15d,%eax' if 'MOV R15L,' in row['before'] else ('mov %ecx,%eax' if 'MOV ECX,' in row['before'] else 'nop'))),'pop %r15','pop %r14','pop %rbx','ret']
arm+=['.section .note.GNU-stack,"",%progbits'];native+=['.section .note.GNU-stack,"",@progbits']
c=r'''
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
PROTOS
static unsigned (*sites[])(void*)={SITES};
static _Alignas(64) _Atomic unsigned count;
static _Atomic unsigned ack, permit,cleanup;
static unsigned payload;
static void *producer(void *unused){
 for(unsigned n=1;n<=1000;n++){
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n-1){}
  payload=n^0x5a5a1234;
  if(atomic_fetch_sub_explicit(&count,1,memory_order_acq_rel)!=1)abort();
  while(atomic_load_explicit(&permit,memory_order_acquire)!=n){}
  atomic_store_explicit(&cleanup,n,memory_order_release);
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n){}
 }
 return 0;
}
int main(void){
 unsigned states=0,zeros=0;
 for(unsigned i=0;i<14;i++)for(unsigned a=0;a<32;a++)for(unsigned k=0;k<4;k++){
  unsigned char data[160];memset(data,0xa5,sizeof data);unsigned v=(unsigned[]){0,1,0x80000000,0xffffffff}[k];memcpy(data+64+a,&v,4);
  if(sites[i](data+64+a)!=v)abort();
  unsigned char expected[160];memset(expected,0xa5,sizeof expected);memcpy(expected+64+a,&v,4);if(memcmp(data,expected,160))abort();states++;
 }
 for(unsigned i=0;i<14;i++){
  atomic_store(&count,1);atomic_store(&ack,0);atomic_store(&permit,0);atomic_store(&cleanup,0);
  pthread_t t;if(pthread_create(&t,0,producer,0))abort();
  for(unsigned n=1;n<=1000;n++){
   while(sites[i](&count)!=0){}
   if(payload!=(n^0x5a5a1234))abort();
   if(atomic_load_explicit(&cleanup,memory_order_acquire)>=n)abort();zeros++;
   atomic_store_explicit(&permit,n,memory_order_release);
   while(atomic_load_explicit(&cleanup,memory_order_acquire)!=n){}
   if(atomic_exchange_explicit(&count,1,memory_order_acq_rel)!=0)abort();
   atomic_store_explicit(&ack,n,memory_order_release);
  }
  pthread_join(t,0);
 }
 printf("PASS sites=14 states=%u publication_cycles=%u zero_before_later_cleanup=%u\n",states,zeros,zeros);
}
'''.replace('PROTOS','\n'.join(protos)).replace('SITES',','.join('site%d'%i for i in range(14)))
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
dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(B/'arm')],text=True);assert 'ldaddal' in dis and 'swpal' in dis
assert rows[0]['stdout']==rows[1]['stdout']
(OUT/'bank.json').write_text(json.dumps(dict(status='PASS',results=rows,sources={n:sha(B/n) for n in ['bank.c','arm.S','native.S']},script_sha256=sha(__file__),scope='Exact F3 memory access sequences, native guest bytes, release decrement/publication and delayed cleanup. Zero observation is explicitly witnessed BEFORE subsequent cleanup; it is not proof of completed later releases. QEMU functional only; no physical weak-memory proof.'),indent=2)+'\n');print(rows[0]['stdout'])
