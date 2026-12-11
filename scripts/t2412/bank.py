"""T2407 directed-bank pattern, narrowed to the exact I/O completion reader."""
from pathlib import Path
import hashlib,json,subprocess
from prepare import prepare,OUT
B=Path('/tmp/me1-build/t2412-bank');B.mkdir(parents=True,exist_ok=True)
r=prepare();row=r['sites'][0];seq=row['sequence'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
arm='.text\n.global observe\nobserve:\n stp x28,x15,[sp,#-16]!\n mov x28,xzr\n mov x16,x0\n'+seq+' mov w0,w15\n ldp x28,x15,[sp],#16\n ret\n.section .note.GNU-stack,"",%progbits\n'
native='.text\n.global observe\nobserve:\n push %r14\n push %r15\n lea -256(%rdi),%r14\n.byte '+','.join('0x'+row['guest_hex'][i:i+2] for i in range(0,14,2))+'\n mov %r15d,%eax\n pop %r15\n pop %r14\n ret\n.section .note.GNU-stack,"",@progbits\n'
c=r'''
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern unsigned observe(void*);
static _Alignas(64) _Atomic unsigned done;
static _Atomic unsigned ack;
static unsigned payload;
static void *producer(void *unused){
 for(unsigned n=1;n<=50000;n++){
  while(atomic_load_explicit(&ack,memory_order_acquire)!=n-1){}
  payload=n^0x5a5a1234;
  atomic_fetch_add_explicit(&done,1,memory_order_acq_rel);
 }
 return 0;
}
int main(void){
 unsigned states=0;
 for(unsigned a=0;a<32;a++)for(unsigned k=0;k<4;k++){
  unsigned char data[160];memset(data,0xa5,sizeof data);unsigned v=(unsigned[]){0,1,0x80000000,0xffffffff}[k];memcpy(data+64+a,&v,4);
  if(observe(data+64+a)!=v)abort();
  unsigned char expected[160];memset(expected,0xa5,sizeof expected);memcpy(expected+64+a,&v,4);if(memcmp(data,expected,160))abort();states++;
 }
 pthread_t t;if(pthread_create(&t,0,producer,0))abort();
 for(unsigned n=1;n<=50000;n++){
  while(observe(&done)!=1){}
  if(payload!=(n^0x5a5a1234))abort();
  if(atomic_exchange_explicit(&done,0,memory_order_acq_rel)!=1)abort();
  atomic_store_explicit(&ack,n,memory_order_release);
 }
 pthread_join(t,0);printf("PASS reader=0x6dc1e0 states=%u completion_handshakes=50000\n",states);
}
'''
for name,data in [('arm.S',arm),('native.S',native),('bank.c',c)]:
 (B/name).write_text(data);(OUT/name).write_text(data)
rows=[]
for mode,cc in [('native','gcc'),('arm','aarch64-linux-gnu-gcc')]:
 cmd=[cc,'-static','-O2','-pthread',str(B/'bank.c'),str(B/(mode+'.S')),'-o',str(B/mode)]
 if mode=='arm':cmd+=['-march=armv8.4-a+rcpc+lse','-mno-outline-atomics']
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 command=[str(B/mode)] if mode=='native' else ['qemu-aarch64-static','-cpu','max',str(B/mode)]
 p=subprocess.run(command,capture_output=True,text=True,timeout=60);assert p.returncode==0,(mode,p.stderr)
 rows.append(dict(mode=mode,command=command,compile=cmd,stdout=p.stdout,binary_sha256=sha(B/mode)))
dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(B/'arm')],text=True)
assert 'ldaddal' in dis and 'swpal' in dis
assert rows[0]['stdout']==rows[1]['stdout']
(OUT/'bank.json').write_text(json.dumps(dict(status='PASS',results=rows,sources={n:sha(B/n) for n in ['bank.c','arm.S','native.S']},script_sha256=sha(__file__),scope='Exact restored reader vs native guest bytes; functional publication/completion with LDADDAL and SWPAL. Not physical weak-memory proof or global 4.2 acceptance.'),indent=2)+'\n');print(rows[0]['stdout'])
