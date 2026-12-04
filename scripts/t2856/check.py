"""Exercise exact Thor LTO codegen in runtime/HLE banks; never recompile HLE."""
from pathlib import Path
import hashlib,json,subprocess,fcntl,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2856';O.mkdir(exist_ok=True);B=Path('/home/icasula/me1-build/t2856');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
C='3c7591a511e1ebcc94fed7a7be972afbf1586d0f'
def blob(path):return subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',C+':'+path])
r=dict(task='T2856',status='PENDING',candidate_commit=C,commands=[],results=[],limits=['QEMU Linux fixture exercises exact native Thor codegen, not Horizon or GPU.','import_map.h original compile hash missing; recovered out header equivalence is not a historical hash.'])
t=json.loads((R/'out/t2850/thor/receipt.json').read_text());s=json.loads((R/'out/t2850/switch/lto-receipt.json').read_text());r['final_candidates']={k:dict(path=j['binary'],sha256=j['binary_sha256']) for k,j in [('thor',t),('switch',s)]}
for x in r['final_candidates'].values():assert sha(x['path'])==x['sha256']
cluster=Path(t['native_object']);assert sha(cluster)==t['native_object_sha256']
selected=t['inherited_selected'];support=[]
for n in ['lift_sync','lift_heap','lift_heap_core','lift_equeue','lift_videoout','sw_trampoline']:
 path=next(p for p in selected if p.endswith('/'+n+'.o'));assert sha(path)==selected[path];support.append(path)
r['codegen']=dict(path=str(cluster),sha256=sha(cluster));r['support']={p:sha(p) for p in support}
S=O/'source';S.mkdir(exist_ok=True)
# Header identities from the exact published candidate source snapshot.
import io,tarfile
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',C,'runtime','scripts/t1987/cache-fixture.c','scripts/t2020','scripts/t2249']))) as f:f.extractall(S,filter='data')
incs=['-I'+str(S/x) for x in ['runtime/switch/source','runtime/bare','runtime/switch/savedata']]+['-I'+str(R/'out/codex-imports/final')]
flags=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-ffunction-sections','-fdata-sections',*incs]
def run(name,cmd,expected=0):
 cmd=list(map(str,cmd));r['commands'].append(cmd);p=subprocess.run(cmd,capture_output=True,timeout=240);(O/(name+'.log')).write_bytes(p.stdout+p.stderr);r['results'].append(dict(name=name,returncode=p.returncode,expected=expected,log_sha256=sha(O/(name+'.log'))));assert p.returncode==expected,name+' exit '+str(p.returncode);print(name,'PASS',flush=True)
try:
 fixture=(S/'scripts/t1987/cache-fixture.c').read_text().replace('unsigned long long lift_tier2_counts[7];','extern unsigned long long lift_tier2_counts[7];')
 fixture+='\nvoid lift_quota_tick(void){abort();}\nvoid lift_terminal_indirect(void){abort();}\nuint64_t me1_identity_for(uint64_t a){(void)a;abort();}\nint me1_apply_function_imports(uint8_t*g,size_t n){(void)g;(void)n;abort();}\nstruct obj_slot{uint64_t vaddr;const char*name;};const struct obj_slot me1_object_slots[1]={{0}};const unsigned me1_object_slot_count=0;\n'
 (O/'runtime-fixture.c').write_text(fixture);r['fixture']=dict(source_sha256=sha(S/'scripts/t1987/cache-fixture.c'),adapted_sha256=sha(O/'runtime-fixture.c'),adaptation='Use real tier2 counter from candidate; unexercised quota/terminal/patch-import boundaries abort rather than emulate success')
 files=[O/'runtime-fixture.c',cluster,*support[:-1]]
 run('runtime-build',[*flags,*files,'-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',B/'runtime'])
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);run('runtime-qemu',['qemu-aarch64-static','-cpu','max',B/'runtime'])
 r['status']='PASS_RUNTIME_PENDING_ABI'
except Exception as exc:r.update(status='FAIL_RUNTIME_HLE',error=str(exc));print(r['status'],str(exc),flush=True)
finally:(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
