"""ASan/UBSan on hash-bound exact comparison/guard bodies; ABI is QEMU-only."""
from pathlib import Path
import hashlib,json,subprocess,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0));H=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t1816');O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp')
slowpath=Path('/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c');fastpath=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_fast_libc.c');ss=slowpath.read_text();fs=fastpath.read_text()
def extract(s,anchor):
 i=s.index(anchor);start=s.index('{',i);depth=1;j=start+1
 while depth:
  if s[j]=='{':depth+=1
  if s[j]=='}':depth-=1
  j+=1
 return s[i:j]
gok=extract(ss,'static int gok(');body=extract(ss,'if (str_eq(name, "memcmp"))');fastg=extract(fs,'static int fast_gok(');fast=extract(fs,'uint64_t lift_fast_memcmp(')
text='#include <stdint.h>\n#include <assert.h>\n#include <stdio.h>\n#include <string.h>\n#include <sys/mman.h>\n#define GUEST_SIZE 0xe0000000ull\n#define FAST_GUEST_SIZE GUEST_SIZE\n#define TIER2_COUNT(i) ((void)0)\nunsigned hle_guard_hits;\nuint8_t *guest;\n#define gmem(off) (guest+(off))\n'+gok+'\n'+fastg+'\n'+fast+'\nstatic uint64_t slow(uint64_t rdi,uint64_t rsi,uint64_t rdx)'+body[body.index('{'):]+'\n'
text+=r'''
static unsigned tests;
static void pair(uint64_t a,uint64_t b,uint64_t n){uint8_t before[4096];memcpy(before,guest,4096);unsigned h=hle_guard_hits;uint64_t s=slow(a,b,n);unsigned delta=hle_guard_hits-h;h=hle_guard_hits;uint64_t f=lift_fast_memcmp(guest,a,b,n);assert(f==s && hle_guard_hits-h==delta && !memcmp(before,guest,4096));tests++;}
int main(void){guest=mmap(0,0xe0001000ull,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest,4096,PROT_READ|PROT_WRITE));assert(!mprotect(guest+0xdffff000ull,4096,PROT_READ|PROT_WRITE));
for(unsigned a=0;a<256;a++)for(unsigned b=0;b<256;b++){guest[64]=a;guest[80]=b;pair(64,80,1);}
for(unsigned n=0;n<65;n++)for(unsigned k=0;k<=n;k++){memset(guest+512,0x77,80);memset(guest+768,0x77,80);if(k<n)guest[768+k]=0x78;pair(513,769,n);pair(512,512,n);pair(512,513,n);}
pair(4095,4095,1);pair(0xdfffffff,0xdfffffff,1);pair(UINT64_MAX,0,0);pair(0,UINT64_MAX,0);pair(0xe0000000,0,0);pair(0xdfffffff,0,2);pair(0,0,UINT64_MAX);pair(0,0xe0000000,0);
assert(!munmap(guest,0xe0001000ull));printf("BODY_ASAN_UBSAN_PASS pairs=%u exact_results_guards_memory_bounds\n",tests);return 0;}
'''
(H/'body-sanitize.c').write_text(text);exe=B/'body-asan-ubsan';cmd=['gcc','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(H/'body-sanitize.c'),'-o',str(exe)];p=subprocess.run(cmd,capture_output=True,text=True);(O/'body-sanitize-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30);(O/'body-sanitize.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
r={'returncode':p.returncode,'stdout':p.stdout,'command':cmd,'scope':'extracted exact comparison and range-check bodies; not assembly or full bridge','sources':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [slowpath,fastpath]},'spans_sha256':{k:hashlib.sha256(x.encode()).hexdigest() for k,x in dict(slow_guard=gok,slow_memcmp=body,fast_guard=fastg,fast_memcmp=fast).items()},'generated_sha256':hashlib.sha256(text.encode()).hexdigest()};(O/'body-sanitize-results.json').write_text(json.dumps(r,indent=2)+'\n');print(p.stdout)
