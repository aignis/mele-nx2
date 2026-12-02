"""Incremental single production object, actual provider banks and receipts."""
import datetime,hashlib,json,os,resource,shutil,subprocess,sys,time
from pathlib import Path
from transform import transform,index,bucket,SEARCH
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
H=Path(__file__).resolve().parent;repo=H.parents[1];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hash';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1781');T.mkdir(exist_ok=True,parents=True)
os.environ['GIT_DIR']=str(repo/'.git') if (repo/'.git').is_dir() else '/mnt/v/masseffect/me1-sw2/.git/worktrees/me1-sw2-da9869'
# Windows-hosted worktree .git metadata is resolved explicitly for Linux git.
meta=(repo/'.git').read_text().strip()[8:];meta=meta.replace('V:/','/mnt/v/').replace('C:/','/mnt/c/')
os.environ['GIT_DIR']=meta;os.environ['GIT_WORK_TREE']=str(repo)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
results=[]
def run(n,cmd,optional=False):
 start=time.monotonic();p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240)
 (O/(n+'.log')).write_text(p.stdout+p.stderr)
 results.append(dict(name=n,command=list(map(str,cmd)),returncode=p.returncode,duration_s=time.monotonic()-start))
 if not optional:assert p.returncode==0,(n,p.stderr[-1500:])
 return p
assert shutil.disk_usage('/mnt/c').free>40*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
parent=read(R/'out/night-20261201/N02-indirect-counter/verification.json');assert parent['checks']['clean_link']=='PASS'
assert sha(B/'dispatch_gen.o')=='1abd3ab3785f41155334bdbfdcd1eecd94b9d8cde71fe7fa348829856c4dc57f'
src=O/'dispatch_gen.c';info=transform(B/'dispatch_gen_patched.c',src);again=T/'repeat.c';transform(B/'dispatch_gen_patched.c',again);assert src.read_bytes()==again.read_bytes()
(O/'transform-analysis.json').write_text(json.dumps(info,indent=2)+'\n')
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();remote=read(O/'precompile-remote.json')['remote_sha'];assert commit==remote
spec=dict(name='N02-immutable-hash-1b',script=dict(local_path=str(H/'transform.py'),git_path='scripts/indirect_hash_n02/transform.py'),inputs=[dict(local_path=str(B/'dispatch_gen_patched.c'))],outputs=[str(src)],command=[sys.executable,str(H/'transform.py'),str(B/'dispatch_gen_patched.c'),str(src)])
(O/'transform.json').write_text(json.dumps(spec,indent=2))
assert sha('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py')=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
flags=read(B/'compile-receipt.json')['command'];flags=flags[:flags.index('-c')];obj=T/'dispatch_gen.o'
run('compile',[sys.executable,Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py'),'--object',obj,'--output-receipt',O/'compile-receipt.json','--source-repo',repo,'--source-commit',commit,'--generated-source',src,'--transform-spec',O/'transform.json','--',*flags,'-c',src,'-o',obj])
shutil.copy2(obj,O/'dispatch_gen.o')
for mode,cc,extra in [('qemu','aarch64-linux-gnu-gcc',['-static']),('ubsan','gcc',['-fsanitize=undefined','-fno-sanitize-recover=all']),('asan','gcc',['-fsanitize=address','-fno-omit-frame-pointer'])]:
 exe=T/('counter-'+mode)
 run('build-'+mode,[cc,'-O2','-pthread',*extra,obj if mode=='qemu' else src,H/'counter.c',B/'stubs.S','-o',exe])
 run('counter-'+mode,(['qemu-aarch64-static','-cpu','max'] if mode=='qemu' else [])+[exe])
# Force binary fallback on every query: unchanged diagnostics must still count once.
f=T/'forced-fallback.c';f.write_text(src.read_text().replace('probe < 16','probe < 0'))
run('build-fallback',['gcc','-O2','-pthread','-fsanitize=undefined','-fno-sanitize-recover=all',f,H/'counter.c',B/'stubs.S','-o',T/'fallback'])
run('forced-fallback',[T/'fallback'])
# Synthetic >16 collision chain wrapping slot 262143: exact search fragment, actual C fallback.
keys=[];k=0
while len(keys)<20:
 if bucket(k)==262143:keys.append(k)
 k+=1
slots,probes=index(keys);assert max(probes)==20 and slots[0]
try:index([0,0]);raise AssertionError('duplicate accepted')
except AssertionError as ex:assert str(ex)=='duplicate keys'
a,_=index([0,1,(1<<64)-1]);assert sum(v!=0 for v in a)==3
search=src.read_text().split('    size_t lo = 0, hi = recomp_dispatch_count;')[1]
syn='#include <stdint.h>\n#include <stddef.h>\n#include <assert.h>\nstatic void target(void){}\ntypedef struct {uint64_t guest_addr;void(*fn)(void);} Row;\nstatic const Row recomp_dispatch_rows[]={'+','.join('{UINT64_C('+str(k)+'),target}' for k in keys)+'};\nstatic const size_t recomp_dispatch_count=20;\nstatic const uint32_t recomp_dispatch_index[262144]={'+','.join('['+str(i)+']='+str(v) for i,v in enumerate(slots) if v)+'};\nstatic void *lookup(uint64_t rip){\n'+SEARCH+'    size_t lo = 0, hi = recomp_dispatch_count;'+search+'\nint main(void){for(size_t i=0;i<20;i++)assert(lookup(recomp_dispatch_rows[i].guest_addr)==(void*)target);assert(!lookup(UINT64_MAX));assert(!lookup(0));}\n'
(T/'synthetic.c').write_text(syn)
run('build-synthetic',['gcc','-O2','-fsanitize=undefined',T/'synthetic.c','-o',T/'synthetic']);run('synthetic',[T/'synthetic'])
for name,fixture,bank,extra in [('cache','cache-fixture.S','cache-adapted.c',[]),('routes','routes-fixture.S','routes-adapted.c',['-pthread','-Wl,-Ttext-segment=0x50000000'])]:
 run('build-'+name,['aarch64-linux-gnu-gcc','-static','-no-pie','-O2',*extra,'-DLIFT_INDIRECT_CACHE','-I'+str(B),B/bank,B/fixture,B/'bare_dispatch_guest.S',obj,'-o',T/name])
 for mode in (['OFF','ON'] if name=='routes' else ['ABI']):run(name+'-'+mode,['qemu-aarch64-static','-cpu','max',T/name]+(['on'] if mode=='ON' else []))
run('isa-object',[sys.executable,R/'out/isa-candidate-runner/templates/audit.py',obj,O/'isa-object.json']);assert not read(O/'isa-object.json')['observed_sme_sve']
# TSan host bank is applicable where runtime shadow mapping is supported.
run('build-tsan',['gcc','-O1','-g','-pthread','-fsanitize=thread',src,H/'counter.c',B/'stubs.S','-o',T/'tsan']);tsan=run('counter-tsan',[T/'tsan'],optional=True)
if tsan.returncode:assert 'unexpected memory mapping' in tsan.stderr
report=dict(task='T1781',status='BANKS_PASS',source_commit=commit,remote_precompile=remote,tests=results,analysis=info,tsan='PASS' if not tsan.returncode else 'UNAVAILABLE_RUNTIME_MAPPING',synthetic_keys=keys,parent_verification_sha256=sha(R/'out/night-20261201/N02-indirect-counter/verification.json'),limits=['Local lookup timings only; no Switch FPS extrapolation','All absent inputs covered structurally; finite cases tested, not all 2^64','Historical generator provenance incomplete; sealed N02 C input retained','Host/QEMU fixture targets, no real game or physical weak-order proof','No link, NRO or FTP'])
(O/'results.json').write_text(json.dumps(report,indent=2)+'\n')
recipe=dict(task='T1781',interface='indirect-hash-compose-v1',parent='N02-indirect-counter',objects_ready=True,status='BANKS_PASS',replace_only='dispatch_gen.o',object='out/night-20261201/indirect-hash/dispatch_gen.o',object_sha256=sha(O/'dispatch_gen.o'),before_sha256=sha(B/'dispatch_gen.o'),receipt='out/night-20261201/indirect-hash/compile-receipt.json',receipt_sha256=sha(O/'compile-receipt.json'),results_sha256=sha(O/'results.json'),source_commit=commit,source_sha256=sha(src),limits=report['limits'],tsan=report['tsan'])
(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('T1781 BANKS_PASS')
