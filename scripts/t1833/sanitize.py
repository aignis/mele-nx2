"""ASan/UBSan on hash-bound exact comparison/guard bodies; ABI is QEMU-only."""
from pathlib import Path
import hashlib,json,subprocess,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0));H=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t1833');O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-strlen')
slowpath=Path('/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c');fastpath=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_fast_libc.c');ss=slowpath.read_text();fs=fastpath.read_text()
def extract(s,anchor):
 i=s.index(anchor);start=s.index('{',i);depth=1;j=start+1
 while depth:
  if s[j]=='{':depth+=1
  if s[j]=='}':depth-=1
  j+=1
 return s[i:j]
gok=extract(ss,'static int gok(');body=extract(ss,'if (str_eq(name, "strlen"))');fastg=extract(fs,'static int fast_gok(');fast=extract(fs,'uint64_t lift_fast_strlen(')
text='#include <stdint.h>\n#include <assert.h>\n#include <stdio.h>\n#include <string.h>\n#include <sys/mman.h>\n#define GUEST_SIZE 0xe0000000ull\n#define FAST_GUEST_SIZE GUEST_SIZE\n#define TIER2_COUNT(i) ((void)0)\nunsigned hle_guard_hits;\nuint8_t *guest;\n#define gmem(off) (guest+(off))\n'+gok+'\n'+fastg+'\n'+fast+'\nstatic uint64_t slow(uint64_t rdi,uint64_t rsi,uint64_t rdx)'+body[body.index('{'):]+'\n'
text+=r'''
static unsigned count;
static void pair(uint64_t a,uint64_t expected){uint8_t before[4096];memcpy(before,guest,4096);unsigned h=hle_guard_hits;assert(slow(a,123,UINT64_MAX)==expected);unsigned delta=hle_guard_hits-h;h=hle_guard_hits;assert(lift_fast_strlen(guest,a,123,UINT64_MAX)==expected);assert(hle_guard_hits-h==delta && !memcmp(before,guest,4096));count++;}
int main(void){guest=mmap(0,0xe0001000ull,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest,0x102000,PROT_READ|PROT_WRITE));assert(!mprotect(guest+0xdff00000ull,0x100000,PROT_READ|PROT_WRITE));
for(unsigned a=0;a<16;a++)for(unsigned n=0;n<128;n++){memset(guest+a,0x80,129);guest[a+n]=0;pair(a,n);}guest[0xdfffffff]=0;pair(0xdfffffff,0);pair(UINT64_MAX,0);pair(0xe0000000,0);
memset(guest+4096,0xff,0x100000);guest[4096+0xfffff]=0;pair(4096,0xfffff);guest[4096+0xfffff]=1;pair(4096,0x100000);memset(guest+0xdff00000,0xff,0x100000);pair(0xdff00000,0x100000);assert(lift_fast_strlen(guest,0xdfffffff,0,0)==UINT64_MAX);puts("STRLEN_ASAN_UBSAN_PASS paired_results_guard_memory_boundaries_cap_sentinel");return 0;}
'''
(H/'body-sanitize.c').write_text(text)
cmd=['gcc','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(H/'body-sanitize.c'),'-o',str(B/'body-sanitize')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'body-sanitize-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'body-sanitize')],capture_output=True,text=True,timeout=60);(O/'body-sanitize.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
(O/'body-sanitize-results.json').write_text(json.dumps(dict(command=cmd,stdout=p.stdout,returncode=p.returncode,sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [slowpath,fastpath]},generated_sha256=hashlib.sha256(text.encode()).hexdigest()),indent=2)+'\n');print(p.stdout)
