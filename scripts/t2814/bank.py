"""Validate corrected Thor shim with existing T2592 cache fixture, retained math object."""
from pathlib import Path
import subprocess,tarfile,io,json,re,fcntl,hashlib,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2814';B=Path('/tmp/me1-build/t2814');B.mkdir(parents=True,exist_ok=True);S=B/'source';S.mkdir(exist_ok=True)
assert json.loads((R/'out/t2806/evaluation.json').read_text())['status']=='COMPLETE_8_PAIRS'
C='1322890a6d28708e1c55879b2825b3227c39711c';G=['git','--git-dir='+str(R/'.git')];blob=lambda c,p:subprocess.check_output([*G,'show',c+':'+p])
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output([*G,'archive',C,'runtime','scripts/t1987/cache-fixture.c','scripts/t2592','scripts/t2249/context_qemu.c','scripts/t2249/context_qemu.S']))) as f:f.extractall(S,filter='data')
original=blob('78bccea1a44dcc4dace7dab085b6bc7b8483690f','runtime/bare/libm_shims.c').decode();ref=original
for n in re.findall(r'^(?:double|int) (\w+)\(',original,re.M):ref=re.sub(r'\b'+n+r'\b','reference_math_dispatch_frame' if n=='me1_math_dispatch_frame' else 'reference_'+n,ref)
(B/'reference.c').write_text(ref.replace('extern uint8_t guest[];','extern uint8_t *guest;'))
fixture=(S/'scripts/t1987/cache-fixture.c').read_text().split('int main(void){')[0];a=fixture.index('const char *me1_name_for(');b=fixture.index('\n',a);fixture=fixture[:a]+'static const char *selected_name;\nstatic unsigned resolve_calls;\nconst char *me1_name_for(uint64_t s){(void)s;resolve_calls++;return selected_name;}'+fixture[b:]
fixture=fixture.replace('void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}','void t2592_nested_trace(void);\nvoid lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;t2592_nested_trace();}')
(B/'cache.c').write_text(fixture+'\n'+(S/'scripts/t2592/cache-main.c').read_text())
names=json.loads((S/'scripts/t2592/operations.json').read_text());(B/'math-operations.inc').write_text(''.join('{"'+n+'",LIFT_OP_'+n+'},\n' for n in names.values()))
incs=['-I'+str(p) for p in [S/'runtime/bare',S/'runtime/switch/source',S/'runtime/switch/savedata',B,R/'out/codex-imports/final',R/'out/pd3-gen',R/'out/lift-gen']];flags=['-static','-O2','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE'];commands=[]
def run(n,c):
 c=list(map(str,c));commands.append(c);p=subprocess.run(c,capture_output=True,text=True,timeout=240);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stdout[-1000:],p.stderr[-2000:]);print(n,'PASS',flush=True)
for mode,path in [('name',R/'out/t2693-runtime/sw_libc_shims.c'),('corrected',R/'out/t2812/corrected-shim.c')]:
 files=[B/'cache.c',B/'reference.c',path,R/'out/t2592-thor-01/sw_libm_shims.o']+[S/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','sync','heap','heap_core','equeue','videoout']]
 run(mode+'-build',['aarch64-linux-gnu-gcc',*flags,*incs,*(['-DTEST_CANDIDATE'] if mode=='corrected' else []),*files,'-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',B/mode])
 with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);run(mode+'-qemu',['qemu-aarch64-static','-cpu','max',B/mode])
run('context-build',['aarch64-linux-gnu-gcc','-static','-O2',*incs,S/'scripts/t2249/context_qemu.c',S/'scripts/t2249/context_qemu.S',S/'runtime/bare/guest_context.S','-o',B/'context'])
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);run('context-qemu',['qemu-aarch64-static',B/'context'])
(O/'validation.json').write_text(json.dumps(dict(status='PASS',commit=C,commands=commands,retained_math_sha256=hashlib.sha256((R/'out/t2592-thor-01/sw_libm_shims.o').read_bytes()).hexdigest(),logs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.glob('*-qemu.log')},scope='Existing T2592 integer/FP bitwise outputs, cold/hot/collision/changed shim/reentry, UNKNOWN/nonmath and context ABI; platform boundaries fixture supplied'),indent=2))
