"""Additional actual ASM state/ABI and forced bound/wrap banks; no production rebuild."""
import hashlib,json,subprocess,time,struct
from pathlib import Path
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/immutable-fastpath';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1792')
results=[]
def run(n,cmd):
 st=time.monotonic();p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,command=list(map(str,cmd)),returncode=p.returncode,duration_s=time.monotonic()-st));assert p.returncode==0,(n,p.stderr[-1800:])
base=(O/'cache-adapted.c').read_text()
extra='''
 recomp_sample_enabled=0;lift_fast_diag_block=0;
 extern uint64_t recomp_indirect_cache[];
 uint64_t *entry=recomp_indirect_cache+((0x20^(0x20>>12))&4095)*4;
 const uint64_t sequences[]={1,3,UINT64_MAX,UINT64_MAX-1,0,2};
 for(unsigned i=0;i<6;i++){
  entry[0]=i&1?0x250270:0x20;entry[1]=0;entry[2]=sequences[i];
  unsigned long olddiag=diag_calls;lift_quota_left=2;cache_call(0x20);inspect(0x20);
  assert(lift_quota_left==1 && diag_calls==olddiag);
  lift_quota_left=UINT32_MAX;cache_jump(0x20);inspect(0x20);
  assert(lift_quota_left==UINT32_MAX-1 && diag_calls==olddiag);
 }
'''
base=base.replace(' puts("INDIRECT_CACHE_CONTRACT_PASS")',extra+' puts("INDIRECT_CACHE_CONTRACT_PASS")')
fixture=(B/'cache-fixture.S').read_text()
assert '0xa000' in fixture
for val in ['0xa000','0x0000','0xf000','0x5000']:
 c=base.replace('0xa0000000',val+'0000');f=fixture.replace('0xa000',val)
 (O/'extended-cache.c').write_text(c);(O/'extended-cache.S').write_text(f)
 exe=T/('state-'+val)
 run('build-state-'+val,['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-DLIFT_INDIRECT_CACHE','-I'+str(H),O/'extended-cache.c',O/'extended-cache.S',O/'bare_dispatch_guest.S',O/'dispatch_gen.o','-o',exe]);run('state-'+val,['qemu-aarch64-static','-cpu','max',exe])
# Algebraically construct >16 collisions in final bucket, crossing index wrap.
mask=(1<<64)-1;inv=pow(0x9e3779b97f4a7c15,-1,1<<64);keys=[]
for n in range(22):
 y=(((262143<<46)+n)*inv)&mask;k=y
 for shift in range(12,64,12):k^=y>>shift
 assert ((((k^(k>>12))*0x9e3779b97f4a7c15)&mask)>>46)==262143
 keys.append(k)
rows=','.join('{UINT64_C('+str(k)+'),(void(*)(void))'+str(4096+i*16)+'}' for i,k in enumerate(keys[:20]))
slots=','.join('['+str((262143+i)&262143)+']='+str(i+1) for i in range(20))
c='#include <stdint.h>\n#include <assert.h>\n#include <stdio.h>\ntypedef struct{uint64_t key;void(*fn)(void);}Row;\nconst Row recomp_dispatch_rows[]={'+rows+'};\nconst uint32_t recomp_dispatch_index[262144]={'+slots+'};\nextern void *asm_resolve(uint64_t);\nint main(void){for(unsigned i=0;i<20;i++)assert(asm_resolve(recomp_dispatch_rows[i].key)==(i<16?(void*)(uintptr_t)(4096+i*16):0));assert(!asm_resolve(UINT64_C('+str(keys[20])+')));puts("ASM_WRAP_COLLISION_BOUND_FALLBACK_PASS");}\n'
(O/'synthetic.c').write_text(c)
run('build-asm-synthetic',['aarch64-linux-gnu-gcc','-O2','-static',O/'synthetic.c',O/'resolver.S','-o',T/'synthetic']);run('asm-synthetic',['qemu-aarch64-static','-cpu','max',T/'synthetic'])
# Compare actual allocated C payloads; visibility edit must not change index/rows/code.
def sections(path):
 b=Path(path).read_bytes();off=struct.unpack_from('<Q',b,40)[0];esz,n,si=struct.unpack_from('<HHH',b,58);s=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*esz) for i in range(n)];st=s[si];names=b[st[4]:st[4]+st[5]];return {names[x[0]:names.index(0,x[0])].decode():b[x[4]:x[4]+x[5]] for x in s if x[1]!=8 and x[2]&2}
a=sections(R/'out/night-20261201/indirect-hash/dispatch_gen.o');b=sections(O/'dispatch_gen.o');assert a==b
for obj in ['dispatch_gen.o','bare_dispatch_guest.o']:
 r=json.loads((O/(obj+'.receipt.json')).read_text());assert hashlib.sha256((O/obj).read_bytes()).hexdigest()==r['object']['sha256']
x=dict(task='T1792',tests=results,status='EXTENDED_BANKS_PASS',all_allocated_C_sections_identical=True,index_sha256=hashlib.sha256(a['.rodata'][:1048576]).hexdigest(),limits=['Bound exhaustion returns failure to original slow path; synthetic resolver does not execute target pointers','No physical weak-order proof; final candidate relocation/startup/ISA gates remain required'])
(O/'results-extended.json').write_text(json.dumps(x,indent=2));print(x['status'])
