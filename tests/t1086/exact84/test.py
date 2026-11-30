import subprocess,sys,re,json,importlib.util,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=R/'out/t1086/exact84/test';O.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'tools'));from dispatch_hash import transform,index,mix,ROW
raw=Path('/home/icasula/e2-t1008-nro84/runtime/switch/build-84-object-wakes-ME1/dispatch_gen_patched.c').read_text()
assert transform(raw)==(R/'out/t1086/exact84/candidate.c').read_text()
keys=[int(m[1],16) for m in ROW.finditer(raw)];assert len(keys)==75320
# Deliberately wrap a long collision chain around slot31 -> slot0; full uint64 keys.
cluster=[];k=1<<48
while len(cluster)<10:
 if mix(k)&31==31:cluster.append(k)
 k+=1
synthetic=sorted(cluster+[0,(1<<64)-1,1<<32,0x8000000000000001])
slots,probes=index(synthetic);assert len(slots)==32 and max(probes)>=10 and slots[31] and slots[0]
fixture=raw[:raw.index('\nvoid _fn_')+1]+''.join('void _fn_0x%x(void);\n'%k for k in synthetic)
fixture+='const dispatch_row recomp_dispatch_rows[] = {\n'+''.join('    { 0x%xull, (void (*)(void))_fn_0x%x },\n'%(k,k) for k in synthetic)+'};\n'+raw[raw.index('const size_t recomp_dispatch_count'):]
def standalone(source,prefix):
 addresses=[int(m[1],16) for m in ROW.finditer(source)]
 mapping={m[2]:i+1 for i,m in enumerate(ROW.finditer(source))}
 source=re.sub(r'\(void \(\*\)\(void\)\)(_fn_0x[0-9a-fA-F]+)',lambda m:'(void (*)(void))(uintptr_t)%d'%mapping[m[1]],source)
 return re.sub(r'\bdispatch_row\b',prefix+'_dispatch_row',source.replace('recomp_',prefix+'_recomp_'))
sources=[standalone(raw,'bin'),standalone(transform(raw),'hash'),standalone(fixture,'sbin'),standalone(transform(fixture),'shash')]
cases=r"""
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
static unsigned long bnotes,hnotes,sbnotes,shnotes;
void bin_recomp_note_target(uint64_t r,unsigned long n){(void)r;assert(!(n&65535));__atomic_add_fetch(&bnotes,1,__ATOMIC_RELAXED);}
void hash_recomp_note_target(uint64_t r,unsigned long n){(void)r;assert(!(n&65535));__atomic_add_fetch(&hnotes,1,__ATOMIC_RELAXED);}
void sbin_recomp_note_target(uint64_t r,unsigned long n){(void)r;assert(!(n&65535));++sbnotes;}
void shash_recomp_note_target(uint64_t r,unsigned long n){(void)r;assert(!(n&65535));++shnotes;}
static void compare(uint64_t r){assert(bin_recomp_lookup_guest(r)==hash_recomp_lookup_guest(r));}
static void scompare(uint64_t r){assert(sbin_recomp_lookup_guest(r)==shash_recomp_lookup_guest(r));}
static void *worker(void *arg){uint64_t x=(uintptr_t)arg+1;for(int i=0;i<65536;i++){x^=x<<13;x^=x>>7;x^=x<<17;compare(x);compare(bin_recomp_dispatch_rows[x%bin_recomp_dispatch_count].guest_addr);}return 0;}
int main(void){
 for(size_t i=0;i<bin_recomp_dispatch_count;i++){
  uint64_t a=bin_recomp_dispatch_rows[i].guest_addr;compare(a);
  assert(hash_recomp_lookup_guest(a)==(void*)(uintptr_t)(i+1));
  if(!i||a-1>bin_recomp_dispatch_rows[i-1].guest_addr){compare(a-1);assert(!hash_recomp_lookup_guest(a-1));}
  if(i+1==bin_recomp_dispatch_count||a+1<bin_recomp_dispatch_rows[i+1].guest_addr){compare(a+1);assert(!hash_recomp_lookup_guest(a+1));}
  compare(a | UINT64_C(0x8000000000000000));
 }
 compare(0);compare(UINT64_MAX);compare(UINT64_C(0x100000000));
 for(size_t i=0;i<sbin_recomp_dispatch_count;i++){uint64_t a=sbin_recomp_dispatch_rows[i].guest_addr;scompare(a);assert(shash_recomp_lookup_guest(a)==(void*)(uintptr_t)(i+1));scompare(a+1);scompare(a-1);}
 for(uint64_t a=0;a<8192;a++){scompare(a);scompare(a+(UINT64_C(1)<<48));}
 assert(!bnotes&&!hnotes&&!sbnotes&&!shnotes);
 /* Disabled sampling still counts every hit and miss, exactly as the control. */
 bin_recomp_lookup_calls=hash_recomp_lookup_calls=65535;
 compare(1);assert(bin_recomp_lookup_calls==65536&&hash_recomp_lookup_calls==65536);assert(!bnotes&&!hnotes);
 bin_recomp_sample_enabled=hash_recomp_sample_enabled=1;
 bin_recomp_lookup_calls=hash_recomp_lookup_calls=65535;
 compare(1);assert(bnotes==1&&hnotes==1);
 for(int sample=0;sample<=1;sample++){
  bin_recomp_sample_enabled=hash_recomp_sample_enabled=sample;
  bin_recomp_lookup_calls=hash_recomp_lookup_calls=0;bnotes=hnotes=0;
  pthread_t ts[4];for(uintptr_t i=0;i<4;i++)assert(!pthread_create(&ts[i],0,worker,(void*)i));
  for(int i=0;i<4;i++)assert(!pthread_join(ts[i],0));
  assert(bin_recomp_lookup_calls==524288&&hash_recomp_lookup_calls==524288);
  assert(bnotes==(sample?8ul:0ul)&&hnotes==(sample?8ul:0ul));
 }
 puts("HASH_BINARY_FULL_CORPUS_COLLISIONS_UINT64_COUNTERS_THREADS_PASS");return 0;
}
"""
(O/'test.c').write_text('\n'.join(sources)+cases)
results=[]
for cc,runner,name in [('gcc',[],'host'),('aarch64-linux-gnu-gcc',['qemu-aarch64-static'],'arm')]:
 subprocess.run([cc,'-O2','-static','-pthread',str(O/'test.c'),'-o',str(O/name)],check=True)
 x=subprocess.check_output([*runner,str(O/name)],text=True);print(name,x.strip(),flush=True);results.append(dict(case=name,result=x.strip()))
# Reject unknown input, duplicate/out-of-range keys, full transformation attempts.
for bad in ['unknown',transform(raw),raw.replace('    size_t lo =','    size_t renamed =')]:
 try:transform(bad)
 except ValueError:pass
 else:raise AssertionError('accepted unknown layout')
for bad in [[1,1],[-1],[1<<64],[]]:
 try:index(bad)
 except ValueError:pass
 else:raise AssertionError('accepted invalid keys')
# Default generator output remains byte-for-byte identical to frozen baseline.
lift=O/'lift';lift.mkdir(exist_ok=True);(lift/'a.s').write_text('\n'.join('.globl _fn_0x%x'%k for k in synthetic))
old=subprocess.check_output(['git','-C',str(R),'show','8588962f:tools/gen_dispatch_table.py'],text=True)
(O/'oldgen.py').write_text(old,encoding='utf-8')
for label,script,args in [('old',O/'oldgen.py',[]),('new',R/'tools/gen_dispatch_table.py',[]),('hash',R/'tools/gen_dispatch_table.py',['--lookup','hash'])]:
 subprocess.run(['python3',str(script),str(lift),str(O/label),*args],check=True,capture_output=True)
assert (O/'old/dispatch_gen.c').read_bytes()==(O/'new/dispatch_gen.c').read_bytes()
assert transform((O/'new/dispatch_gen.c').read_text())==(O/'hash/dispatch_gen.c').read_text()
subprocess.run(['python3',str(R/'scripts/patch_dispatch_counter.py')],input=(O/'hash/dispatch_gen.c').read_text(),text=True,capture_output=True,check=True)
(O/'result.json').write_text(json.dumps(dict(corpus_entries=len(keys),synthetic_addresses=[hex(x) for x in synthetic],wrap_collision_max=max(probes),cases=results,multithread_workers=4,sampling_policies=[0,1],binary_default_unchanged=True,unknown_rejected=7),indent=2))
