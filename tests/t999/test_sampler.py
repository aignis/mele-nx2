"""Native unit check of sample ABI, completed return/context and disabled window."""
import csv,subprocess,tempfile
from pathlib import Path
T=Path(__file__).resolve().parent
h=r"""
#include <stdint.h>
#include <string.h>
unsigned char arena[32],*guest=arena;
int slot=-1;int me1_current_slot(void){return slot;}
uint64_t t999_parent_hle(const char*n,const uint64_t*a,void*r){return 0x80020060;}
void t999_begin(void);void t999_end(void);void t999_block(uint64_t);
uint64_t __wrap_hle_dispatch_frame(const char*,const uint64_t*,void*);
int main(void){uint64_t a[8]={0},ret=0x123456;memcpy(arena,&ret,8);
 for(int i=0;i<256;i++)t999_block(0xbad);
 t999_begin();
 for(int i=0;i<64;i++)__wrap_hle_dispatch_frame("trylock",a,0);
 for(int i=0;i<512;i++)t999_block(0xabc);
 slot=2;for(int i=0;i<64;i++)__wrap_hle_dispatch_frame("worker",a,0);slot=-1;
 t999_end();return 0;}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'h.c').write_text(h)
 subprocess.run(['cc','-O2','-Wall','-Wextra',str(T/'sample.c'),str(p/'h.c'),'-o',str(p/'test')],check=True,capture_output=True)
 run=subprocess.run([str(p/'test')],cwd=p,capture_output=True,text=True,check=True)
 rows=list(csv.DictReader((p/'t999.tsv').open(),delimiter='\t'))
 assert len(rows)==2
 assert all(r['hle']=='trylock' and r['gret']=='123456' and r['result']=='80020060' for r in rows)
 assert {r['kind']:int(r['samples']) for r in rows}=={'0':2,'1':1}
 assert 'blocks=512 hle=64' in run.stdout and 'dropped=0' in run.stdout
 print('PASS: window, strides, guest return ABI, completed HLE result, worker exclusion')
