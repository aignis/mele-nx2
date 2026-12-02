from pathlib import Path
import subprocess,json,hashlib,shutil,time,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
R=Path('/mnt/v/masseffect/me1-sw2');D=Path(__file__).resolve().parent;Q=R/'out/night-20261201/quota-native';F=R/'out/night-20261201/immutable-fastpath';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1810');P=Path('/home/icasula/e1-t1446-terminal-runtime');S=P/'runtime/switch/source';results=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(n,cmd,rc=0):
 cmd=list(map(str,cmd));t=time.monotonic();p=subprocess.run(cmd,capture_output=True,text=True,timeout=240);(D/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,command=cmd,returncode=p.returncode,expected=rc,seconds=time.monotonic()-t));print(n,p.returncode,flush=True);assert p.returncode==rc,(n,p.stderr[-2000:])
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
pub=json.loads((D/'publication.json').read_text());commit=pub['commit'];repo=pub['repository'];wrapper=R.parent/'wt-e1-native-compose/scripts/compile_with_receipt.py';assert sha(wrapper)=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
flags=json.loads((B/'compile-receipt.json').read_text())['command'];flags=flags[:flags.index('-c')]
for obj,src in [('bare_dispatch_guest.o','bare_dispatch_guest.S'),('dispatch_gen.o','dispatch_gen.c')]:
 cmd=['python3',wrapper,'--object',T/obj,'--output-receipt',D/(obj+'.receipt.json'),'--source-repo',repo,'--source-commit',commit,'--source',str((D/src).relative_to(R))+'='+str(D/src)]
 extra=[]
 if src.endswith('.S'):cmd+=['--header',str((D/'guest_context_asm.h').relative_to(R))+'='+str(D/'guest_context_asm.h')];extra=['-DLIFT_INDIRECT_CACHE','-I'+str(D)]
 run('compile-'+obj,cmd+['--',*flags,*extra,'-c',D/src,'-o',T/obj]);shutil.copy2(T/obj,D/obj)
 run('isa-'+obj,['python3',R/'out/isa-candidate-runner/templates/audit.py',D/obj,D/(obj+'.isa.json')]);isa=json.loads((D/(obj+'.isa.json')).read_text());assert not isa['prohibited'] and not isa['observed_sme_sve']
base=['-static','-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-I'+str(S),'-I'+str(P/'runtime/bare'),'-I'+str(D)]
def bank(n,c,fixture,obj=None):
 run('build-'+n,['aarch64-linux-gnu-gcc',*base,c,P/'runtime/bare/guest_context.c',D/'context.S',fixture,D/'bare_dispatch_guest.S',*([D/'dispatch_gen.o'] if obj is None else obj),'-Wl,--gc-sections','-o',T/n]);run(n,['qemu-aarch64-static','-cpu','max',T/n])
bank('candidate',D/'candidate.c',B/'cache-fixture.S')
run('extended',['python3',D/'extend.py']);run('gates',['python3',D/'gates.py'])
# Full linked production macro + new native TLS path with a null synthetic fn row.
c=(R/'out/night-20261201/immutable-fastpath-ready/null-fallback.c').read_text()
c=c.replace('__thread unsigned lift_quota_left=100;','#include "lift_threads.c"\n')
c=c.replace('if(lift_quota_left>1)--lift_quota_left;else lift_quota_left=100;', 'lift_quota_tick();')
c=c.replace('int main(void){','void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}\nuint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){abort();}\nint main(void){native_enabled=1;lift_yield_quota=4096;me1_threads_activate_main();\nfor(unsigned native=0;native<2;native++)for(unsigned qi=0;qi<4;qi++){lift_preemptive_mode=native;g_started=0;unsigned qs[]={0,1,2,UINT32_MAX};')
c=c.replace('lift_quota_left=100;', 'lift_quota_left=qs[qi];').replace('lift_quota_left==99', 'lift_quota_left==(native?qs[qi]:(qs[qi]>1?qs[qi]-1:4096))').replace(' puts("NULL_FN', ' }\n puts("NULL_FN')
(D/'null-fallback.c').write_text(c);bank('null-fallback',D/'null-fallback.c',B/'cache-fixture.S',[])
# Actual shared probe unchanged: rerun exhaustive pointer oracle against new producer object.
run('build-resolver',['aarch64-linux-gnu-gcc','-static','-O2',F/'resolver.c',F/'resolver.S',D/'dispatch_gen.o',B/'stubs.S','-o',T/'resolver']);run('resolver',['qemu-aarch64-static','-cpu','max',T/'resolver'])
# Edge discriminator kills missing-null-guard mutant; macro byte equality is mandatory.
s=(D/'bare_dispatch_guest.S').read_text();m=s[s.index('.macro IMMUTABLE_PROBE'):];m=m[:m.index('.endm')+5];assert m in (F/'resolver.S').read_text()
N=R/'out/night-20261201/immutable-fastpath-ready'
for name,source,rc in [('edge','probe-edge.S',0),('mutant','probe-edge-mutant.S',23)]:
 run('build-'+name,['aarch64-linux-gnu-gcc','-static','-O2',N/'probe-edge.c',N/source,'-o',T/name]);run(name,['qemu-aarch64-static','-cpu','max',T/name],rc)
(D/'results.json').write_text(json.dumps(dict(task='T1810',compile_source_commit=commit,tests=results),indent=2));print('COMBINED_BANKS_PASS')
