"""Prepare isolated diagnostic-OFF startup timing, never executes Thor."""
from pathlib import Path
import argparse,json,hashlib,shutil,subprocess,re
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--adapter-commit');a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=False)
B=Path('/mnt/v/masseffect/me1-sw2/out/t2950/joint-v2');r=json.loads((B/'receipt.json').read_text());S=O/'source';shutil.copytree(B/'source',S)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in r['compiled'].items():assert sha(S/n)==h,n
# The tested prefix stays below 0x3000000; use the T2958 64 MiB isolated arena.
for h in S.rglob('lift_guest_arena.h'):
 text=h.read_text();text=re.sub(r'#define LIFT_GUEST_SIZE[^\n]*', '#define LIFT_GUEST_SIZE (64ull * 1024ull * 1024ull)',text);h.write_text(text)
m=(S/'machine.h').read_text();m=re.sub(r'printf\("WRITE.*?;(?=memcpy)', '',m);assert 'WRITE pc=' not in m;(S/'machine.h').write_text(m)
if a.adapter_commit:
 raw=subprocess.check_output(['/mnt/c/Program Files/Git/cmd/git.exe','-C','V:/masseffect/me1-sw2','show',a.adapter_commit+':runtime/cpp/emitted_step.h'])
 (S/'runtime/cpp/emitted_step.h').write_bytes(raw)
b=(S/'bank.cpp').read_text();b=b.replace('#include <assert.h>','#include <assert.h>\n#include <time.h>\n#include <stdlib.h>\n#define printf(...) ((void)0)\ninline void* operator new(size_t,void*p){return p;}')
b=b.replace('int main(int argc,char**argv){','static uint64_t elapsed;\nstatic void traverse(){\n int argc=2;const char*argv[]={"bank","entry"};')
b=b.replace(' assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();','')
if a.adapter_commit:
 b=b.replace('uint64_t n=candidate_budget(&c,e.quota);assert(n&&n<=e.quota);for(uint64_t i=0;i<n;i++)e.tick();return true;','return dispatch_emitted(e,c,candidate_budget);')
b=b.replace('provider,observe','provider,nullptr')
b=b.replace(' e.run_until(0x20,0x2faffd0);',' struct timespec t0,t1;clock_gettime(CLOCK_MONOTONIC,&t0);\n e.run_until(0x20,0x2faffd0);clock_gettime(CLOCK_MONOTONIC,&t1);elapsed=(t1.tv_sec-t0.tv_sec)*1000000000ULL+t1.tv_nsec-t0.tv_nsec;')
b=b.replace(' uint64_t a,b;',' final_context=c;\n uint64_t a,b;')
b=b.replace('static uint64_t elapsed;','static GuestContext final_context;static uint64_t elapsed;')
b+='''
#undef printf
static uint64_t hash(const void*p,size_t n){auto*b=(const unsigned char*)p;uint64_t h=1469598103934665603ULL;while(n--)h=(h^*b++)*1099511628211ULL;return h;}
int main(){
 assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 auto*initial=(unsigned char*)malloc(LIFT_GUEST_SIZE);auto*expected=(unsigned char*)malloc(LIFT_GUEST_SIZE);assert(initial&&expected);memcpy(initial,guest,LIFT_GUEST_SIZE);
 unsigned repeats=getenv("ME1_TIMING_REPEATS")?strtoul(getenv("ME1_TIMING_REPEATS"),nullptr,10):2;assert(repeats>0);
 GuestContext reference{};uint64_t total=0;
 for(unsigned i=0;i<repeats;i++){
  memcpy(guest,initial,LIFT_GUEST_SIZE);registry.~AtexitRegistry();new(&registry) AtexitRegistry();highs=steps=0;
  traverse();total+=elapsed;
  assert(final_context.rip==0x20&&final_context.rsp==0x2faffd0&&highs==2);
  if(!i){reference=final_context;memcpy(expected,guest,LIFT_GUEST_SIZE);}else{assert(!memcmp(&reference,&final_context,sizeof reference));assert(!memcmp(expected,guest,LIFT_GUEST_SIZE));}
 }
 printf("PASS prefix=80->20 registrations=2 callbacks=0 quota_expected=48 quota_checked_by_T2958_pending\\n");
 printf("{\\"diagnostics\\":false,\\"traversals\\":%u,\\"ns_per_traversal\\":%.3f,\\"checksum\\":\\"%llx-%llx\\"}\\n",repeats,(double)total/repeats,(unsigned long long)hash(&reference,sizeof reference),(unsigned long long)hash(expected,LIFT_GUEST_SIZE));
}
'''
b=b.replace('lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")','lift_arena_load_image(getenv("ME1_GUEST_IMAGE")?getenv("ME1_GUEST_IMAGE"):"/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")')
b=b.replace('final_context=c;', 'assert(c.mem_base==guest);final_context=c;final_context.mem_base=nullptr;')
(S/'bank.cpp').write_text(b)
cmds=[]
for mode in ['instruction','block']:
 c=next(c for c in r['commands'] if c[-1]==str(B/(mode+'.elf')))
 c=[x.replace(str(B/'source'),str(S)).replace(str(B/(mode+'.elf')),str(O/(mode+'.elf')))for x in c]
 subprocess.run(c,check=True);cmds.append(c)
logs=[]
for mode in ['instruction','block']:
 p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(O/(mode+'.elf'))],capture_output=True,text=True,check=True);(O/(mode+'.log')).write_text(p.stdout+p.stderr);j=json.loads(p.stdout.splitlines()[-1]);logs.append(j)
assert logs[0]['checksum']==logs[1]['checksum']
receipt=dict(task='T2967',status='QEMU_SAME_PREFIX_PREPARED_NO_THOR',adapter_commit=a.adapter_commit,commands=cmds,binaries={m:dict(binary=str(O/(m+'.elf')),binary_sha256=sha(O/(m+'.elf')))for m in ['instruction','block']},compiled_inputs={str(p.relative_to(S)):sha(p)for p in S.rglob('*')if p.is_file()and '__pycache__'not in str(p)},qemu=logs,limits=['T2950 local budget adapter only; replace with corrected adapter and pass T2958 before timing','Snapshot restoration, registry reset, final context/full-memory verification excluded from clock; provider validation remains common timed overhead','No game FPS, GPU or physical-console claim'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS QEMU same initial image, full final memory/context checksum, 0x80->0x20')
