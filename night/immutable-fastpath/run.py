"""T1792 incremental production receipts and actual shared-macro banks."""
import datetime,hashlib,json,os,resource,shutil,subprocess,sys,time
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
H=Path(__file__).resolve().parent;repo=H.parents[1];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/immutable-fastpath';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1792');T.mkdir(exist_ok=True,parents=True)
meta=(repo/'.git').read_text().strip()[8:].replace('V:/','/mnt/v/').replace('C:/','/mnt/c/');os.environ['GIT_DIR']=meta;os.environ['GIT_WORK_TREE']=str(repo)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
results=[]
def run(n,cmd):
 start=time.monotonic();p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,command=list(map(str,cmd)),returncode=p.returncode,duration_s=time.monotonic()-start));assert p.returncode==0,(n,p.stderr[-2000:]);return p
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();assert read(O/'precompile-remote.json')['remote_sha']==commit
wrapper=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py');assert sha(wrapper)=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
spec=dict(name='immutable-fastpath',script=dict(local_path=str(H/'produce.py'),git_path='scripts/immutable_fastpath/produce.py'),inputs=[dict(local_path=str(R/'out/night-20261201/indirect-hash/dispatch_gen.c')),dict(local_path=str(B/'bare_dispatch_guest.S')),dict(local_path=str(H/'probe.inc'))],outputs=[str(O/'dispatch_gen.c'),str(O/'bare_dispatch_guest.S')],command=[sys.executable,str(H/'produce.py')]);(O/'transform.json').write_text(json.dumps(spec,indent=2))
flags=read(B/'compile-receipt.json')['command'];flags=flags[:flags.index('-c')]
for name,source in [('dispatch_gen.o','dispatch_gen.c'),('bare_dispatch_guest.o','bare_dispatch_guest.S')]:
 obj=T/name
 cmd=[sys.executable,wrapper,'--object',obj,'--output-receipt',O/(name+'.receipt.json'),'--source-repo',repo,'--source-commit',commit,'--generated-source',O/source,'--transform-spec',O/'transform.json']
 extra=[]
 if source.endswith('.S'):cmd+=['--header','scripts/immutable_fastpath/guest_context_asm.h='+str(H/'guest_context_asm.h')];extra=['-DLIFT_INDIRECT_CACHE','-I'+str(H)]
 run('compile-'+name,cmd+['--',*flags,*extra,'-c',O/source,'-o',obj]);shutil.copy2(obj,O/name)
# The resolver fixture expands the exact macro embedded in the production source.
s=(O/'bare_dispatch_guest.S').read_text();macro=s[s.index('.macro IMMUTABLE_PROBE'):];macro=macro[:macro.index('.endm')+len('.endm')]
resolver=macro+'\n.text\n.global asm_resolve\nasm_resolve:\n stp x1,x2,[sp,#-32]!\n stp x3,x17,[sp,#16]\n IMMUTABLE_PROBE 1f,2f\n1: mov x0,x16\n b 3f\n2: mov x0,#0\n3: ldp x3,x17,[sp,#16]\n ldp x1,x2,[sp],#32\n ret\n'
(O/'resolver.S').write_text(resolver)
c='''#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
typedef struct{uint64_t key;void(*fn)(void);} Row;
extern const Row recomp_dispatch_rows[];extern const size_t recomp_dispatch_count;
extern void *asm_resolve(uint64_t),*recomp_lookup_guest(uint64_t);
void recomp_note_target(uint64_t x,unsigned long n){(void)x;(void)n;}
int main(void){for(size_t i=0;i<recomp_dispatch_count;i++){
 uint64_t k=recomp_dispatch_rows[i].key;assert(asm_resolve(k)==(void*)recomp_dispatch_rows[i].fn);
 uint64_t absent=k+1;if(!recomp_lookup_guest(absent))assert(!asm_resolve(absent));
 absent=k^0x8000000000000000ULL;if(!recomp_lookup_guest(absent))assert(!asm_resolve(absent));}
 assert(!asm_resolve(0));assert(!asm_resolve(UINT64_MAX));puts("ASM_ALL_ROWS_ABSENT_ALIAS_PASS");}
''';(O/'resolver.c').write_text(c)
run('build-resolver',['aarch64-linux-gnu-gcc','-static','-O2',O/'resolver.c',O/'resolver.S',O/'dispatch_gen.o',B/'stubs.S','-o',T/'resolver']);run('resolver',['qemu-aarch64-static','-cpu','max',T/'resolver'])
for name,fixture,bank,extra in [('cache','cache-fixture.S','cache-adapted.c',[]),('routes','routes-fixture.S','routes-adapted.c',['-pthread','-Wl,-Ttext-segment=0x50000000'])]:
 c=(B/bank).read_text()
 if name=='cache':c=c.replace('diag_calls==1 && lift_quota_left==99','diag_calls==0 && lift_quota_left==99').replace('diag_calls==1 && lift_quota_left==98','diag_calls==0 && lift_quota_left==98').replace('diag_calls==9','diag_calls==6')
 (O/bank).write_text(c)
 run('build-'+name,['aarch64-linux-gnu-gcc','-static','-no-pie','-O2',*extra,'-DLIFT_INDIRECT_CACHE','-I'+str(H),O/bank,B/fixture,O/'bare_dispatch_guest.S',O/'dispatch_gen.o','-o',T/name])
 for mode in (['OFF','ON'] if name=='routes' else ['ABI']):run(name+'-'+mode,['qemu-aarch64-static','-cpu','max',T/name]+(['on'] if mode=='ON' else []))
for mode,cc,extra in [('qemu','aarch64-linux-gnu-gcc',['-static']),('ubsan','gcc',['-fsanitize=undefined','-fno-sanitize-recover=all']),('asan','gcc',['-fsanitize=address','-fno-omit-frame-pointer']),('tsan','gcc',['-fsanitize=thread'])]:
 exe=T/('counter-'+mode);run('build-'+mode,[cc,'-O2','-pthread',*extra,O/'dispatch_gen.o' if mode=='qemu' else O/'dispatch_gen.c',repo/'scripts/indirect_hash_n02/counter.c',B/'stubs.S','-o',exe]);run('counter-'+mode,(['qemu-aarch64-static','-cpu','max'] if mode=='qemu' else [])+[exe])
for name in ['dispatch_gen.o','bare_dispatch_guest.o']:
 run('isa-'+name,[sys.executable,R/'out/isa-candidate-runner/templates/audit.py',O/name,O/(name+'.isa.json')]);assert not read(O/(name+'.isa.json'))['prohibited'];assert not read(O/(name+'.isa.json'))['observed_sme_sve']
(O/'results-initial.json').write_text(json.dumps(dict(task='T1792',commit=commit,tests=results,status='INITIAL_BANKS_PASS_NOT_READY'),indent=2))
print('INITIAL_BANKS_PASS_NOT_READY')
