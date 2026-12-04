"""Current bridge/lookup ABI, publication and route gates under QEMU."""
from pathlib import Path
import subprocess,sys,json,re,fcntl,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2847');O.mkdir(exist_ok=True,parents=True);B=Path('/tmp/me1-build/t2847');B.mkdir(exist_ok=True,parents=True)
reports=[]
def run(cmd,name,ok=0):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==ok,(name,p.returncode,p.stderr[-1800:]);print(name,'PASS',flush=True);return p.stdout
lift=B/'lift';lift.mkdir(exist_ok=True);(lift/'tiny.s').write_text('.globl _fn_0x100\n.globl _fn_0x1000100\n')
run([sys.executable,W/'tools/gen_dispatch_table.py',lift,B],'generate')
s=(B/'dispatch_gen.c').read_text().replace('void *recomp_lookup_guest(uint64_t rip) {','_Thread_local unsigned long directed_lookups;\nvoid *recomp_lookup_guest(uint64_t rip) {\n ++directed_lookups;')
(B/'dispatch_gen.c').write_text(s)
c=(W/'tests/arm64/indirect/cache_contract.c').read_text().replace('unsigned lift_quota_left=100,lift_fast_diag_block,recomp_sample_enabled;','__thread unsigned lift_quota_left=100,lift_preemptive_mode;unsigned lift_fast_diag_block;extern int recomp_sample_enabled;')
c=c.replace('static unsigned long lookups,diag_calls;','extern _Thread_local unsigned long directed_lookups;\n#define lookups directed_lookups\nstatic unsigned long diag_calls;')
c=re.sub(r'void \*recomp_lookup_guest\(uint64_t rip\)\{[^}]*\}','void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}',c)
c=c.replace('extern void cache_call','extern void _fn_0x100(void),_fn_0x1000100(void);\nextern void cache_call').replace('rip==0x100 ? cache_target : cache_target_alt','rip==0x100 ? _fn_0x100 : _fn_0x1000100')
c=c.replace(' puts("INDIRECT_CACHE_CONTRACT_PASS")',' lift_preemptive_mode=1;lift_quota_left=0;cache_call(0x100);inspect(0x100);assert(lookups==7 && lift_quota_left==0);\n puts("INDIRECT_CACHE_CONTRACT_PASS")')
(B/'cache.c').write_text(c);(B/'alias-cache.S').write_text('.text\n.global _fn_0x100,_fn_0x1000100\n_fn_0x100: b cache_target\n_fn_0x1000100: b cache_target_alt\n')
c=(W/'scripts/t2847/routes.c').read_text().replace('__thread unsigned lift_quota_left=100;','__thread unsigned lift_quota_left=100,lift_preemptive_mode;').replace('unsigned lift_fast_diag_block,recomp_sample_enabled;','unsigned lift_fast_diag_block;')
c=c.replace('static _Atomic unsigned lookups;','extern _Thread_local unsigned long directed_lookups;\n#define lookups directed_lookups')
c=re.sub(r'void \*recomp_lookup_guest\(uint64_t rip\)\{.*?\n\}','void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}',c,flags=re.S).replace('lookups=%u','lookups=%lu')
(B/'routes.c').write_text(c);(B/'alias-routes.S').write_text('.text\n.global _fn_0x100,_fn_0x1000100\n_fn_0x100: b target_a\n_fn_0x1000100: b target_b\n')
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for row in [0,1]:
  for stats in [0,1]:
   flags=['-DLIFT_INDIRECT_CACHE']+(['-DLIFT_INDIRECT_ROW_CACHE'] if row else [])+(['-DLIFT_INDIRECT_STATS'] if stats else [])
   for kind,extra in [('cache',[W/'tests/arm64/indirect/cache_fixture.S']),('routes',[W/'scripts/t2847/routes.S',W/'runtime/bare/guest_context.S'])]:
    n=f'{kind}-row{row}-stats{stats}';cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-I'+str(W/'runtime/bare'),*flags,B/(kind+'.c'),*extra,B/('alias-'+kind+'.S'),B/'dispatch_gen.c',W/'runtime/bare/dispatch_guest.S','-o',B/n];run(cmd,n+'-build');reports.append(dict(case=n,result=run(['qemu-aarch64-static','-cpu','max',B/n],n)))
 for mode in ['none','legacy','row']:
  run([sys.executable,W/'scripts/t2847/run_slow.py','--stats-off','--cache',mode,'--out',O/('slow-'+mode)],'slow-'+mode)
(O/'directed.json').write_text(json.dumps(dict(status='PASS',cases=reports,scope='Current real generated lookup; colliding same-slot publication by four threads; live state, TLS quota/preemptive, sampler/diag guards, host/external and negative ABI controls'),indent=2))
