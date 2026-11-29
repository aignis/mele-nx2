import subprocess,tempfile,csv
from pathlib import Path
T=Path(__file__).resolve().parent
c=r'''
#define _GNU_SOURCE
#include <stdint.h>
#include <sys/mman.h>
#include <string.h>
#include <assert.h>
unsigned char *guest;int slot=-1;
int me1_current_slot(void){return slot;}
const char *me1_name_for(uint64_t site){return "test";}
typedef struct {uint64_t x[31],sp,nzcv,fpcr,fpsr,pad;unsigned char q[32][16];} Snap;
int t1018_read_guest(uint64_t,void*,unsigned long);
void t1018_begin(void);void t1018_end(void);void t1018_enter(const Snap*,unsigned);void t1018_leave(const Snap*,unsigned);void t1018_slow(void);
int main(void){guest=mmap(0,32768,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(guest!=MAP_FAILED);
 Snap s={0};s.x[24]=8192;s.x[22]=16;s.x[26]=4096;uint64_t ret=0xabc;memcpy(guest+4096,&ret,8);
 t1018_begin();uint64_t probe;assert(!t1018_read_guest(0,&probe,8));assert(!t1018_read_guest(3584ull*1024*1024-4,&probe,8));assert(!mprotect(guest+24576,4096,PROT_NONE));assert(!t1018_read_guest(24576,&probe,8));
 for(int i=0;i<=48;i++){
  s.x[24]=i==48?0:8192;t1018_enter(&s,1);
  if(i==16){uint32_t n=8;memcpy(guest+8192+0xb0,&n,4);}
  s.x[26]+=8;t1018_leave(&s,1);s.x[26]-=8;
 }
 for(int i=0;i<257;i++){t1018_enter(&s,2);if(i==256)t1018_slow();s.x[19]=0xfeed;t1018_leave(&s,2);}
 for(int i=0;i<33;i++)t1018_enter(&s,1);
 for(int i=0;i<33;i++)t1018_leave(&s,1);
 slot=1;t1018_enter(&s,1);t1018_leave(&s,1);slot=-1;
 t1018_end();return 0;}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.c').write_text(c)
 subprocess.run(['cc','-O2','-Wall','-Wextra',str(T/'state.c'),str(p/'test.c'),'-o',str(p/'test')],check=True,capture_output=True)
 v=subprocess.run([str(p/'test')],cwd=p,capture_output=True,text=True,check=True)
 rows=list(csv.DictReader((p/'t1018.tsv').open(),delimiter='\t'))
 assert {r['class'] for r in rows if r['kind']=='1'}=={'0','1','2'}
 assert {r['slow'] for r in rows if r['kind']=='2'}=={'0','1'}
 assert all(r['result']=='feed' for r in rows if r['kind']=='2')
 assert 'lost=1 unbalanced=0 pending=0' in v.stdout,v.stdout
 print('PASS: useful/zero/indeterminate, rejected reads, fast/slow result, bounded nesting, worker exclusion; '+v.stdout.strip())
