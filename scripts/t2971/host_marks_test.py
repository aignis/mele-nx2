import subprocess, tempfile, sys
from pathlib import Path
source=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='t2957-') as tmp:
 d=Path(tmp)
 (d/'switch.h').write_text('#include <stdint.h>\ntypedef uint64_t u64;\nstatic u64 armGetSystemTick(void){return 123;}\nstatic void svcOutputDebugString(const char*s,u64 n){(void)s;(void)n;}\n')
 harness=r'''
#include <stdio.h>
#include <errno.h>
#include <unistd.h>
#include <assert.h>
static int fault,closed,flushed,synced,ctors;
static FILE *fake_open(const char*p,const char*m){(void)p;(void)m;if(fault==1){errno=EACCES;return NULL;}return (FILE*)1;}
static size_t fake_write(const void*p,size_t a,size_t n,FILE*f){(void)p;(void)a;(void)f;if(fault==2){errno=EIO;return 0;}return n;}
static int fake_flush(FILE*f){(void)f;flushed++;return fault==3?-1:0;}
static int fake_fd(FILE*f){(void)f;return 5;}
static int fake_sync(int f){(void)f;synced++;return fault==4?-1:0;}
static int fake_close(FILE*f){(void)f;closed++;return fault==5?-1:0;}
#define fopen fake_open
#define fwrite fake_write
#define fflush fake_flush
#define fileno fake_fd
#define fsync fake_sync
#define fclose fake_close
#include "SOURCE"
void __real___libc_init_array(void){ctors++;}
int main(void){
 for(fault=0;fault<=5;fault++){
  first_error=0;error_phase=0;closed=flushed=synced=0;errno=0;
  int ok=T2957Mark("HOST_TEST");
  assert(ok==(fault==0));assert((T2957LogError()!=0)==(fault!=0));
  assert(T2957LogPhase()==(fault==0?0:fault==1?1:2));
  assert(closed==(fault==1?0:1));assert(flushed==closed);assert(synced==closed);
 }
 fault=0;first_error=0;__wrap___libc_init_array();assert(ctors==1);
 puts("PASS success + open/write/flush/fsync/close faults; close on all acquired files; real ctor runner called once");
}
'''.replace('SOURCE',str(source))
 (d/'test.c').write_text(harness)
 subprocess.run(['cc','-DREXGLUE_T2957_PROBE=1','-Wall','-Wextra','-Werror','-I',str(d),str(d/'test.c'),'-o',str(d/'test')],check=True)
 subprocess.run([str(d/'test')],check=True)
