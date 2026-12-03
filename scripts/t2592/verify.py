"""Frozen-source exact math, real dispatcher/cache and ARM bridge contracts."""
from pathlib import Path
import argparse, fcntl, hashlib, json, re, subprocess, shutil, tarfile, io, os

W=Path(__file__).resolve().parents[2]
G=Path('/mnt/v/masseffect/me1-sw2/.git')
R=Path('/mnt/v/masseffect/me1-sw2')
BASE='78bccea1a44dcc4dace7dab085b6bc7b8483690f'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(commit,path):
    return subprocess.check_output(['git','--git-dir='+str(G),'show',commit+':'+path])

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--commit',required=True);a=p.parse_args()
    O=a.out;O.mkdir(parents=True,exist_ok=False)
    B=O/'prepared';B.mkdir()
    S=B/'source';S.mkdir()
    paths=['runtime','scripts/t2039','scripts/t2592','scripts/t1987/cache-fixture.c','tests/hle','tests/hle_reentry','tests/spin_yield']
    archive=subprocess.check_output(['git','--git-dir='+str(G),'archive',a.commit,*paths])
    identity=[]
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            if not member.isfile():continue
            data=tar.extractfile(member).read();q=S/member.name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data)
            identity.append(dict(path=member.name,sha256=hashlib.sha256(data).hexdigest()))
    (O/'source-identity.json').write_text(json.dumps(dict(commit=a.commit,archive_sha256=hashlib.sha256(archive).hexdigest(),sources=identity),indent=2))
    before_ids=blob(BASE,'runtime/switch/source/lift_hle_route.h').decode()
    ids=lambda text:dict(re.findall(r'(LIFT_OP_\w+)=(\d+)',text))
    old_ids=ids(before_ids);new_ids=ids((S/'runtime/switch/source/lift_hle_route.h').read_text())
    assert all(new_ids[k]==v for k,v in old_ids.items()) and len(new_ids)==len(old_ids)+57
    ctx=blob('9939926b','scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c')
    assert hashlib.sha256(ctx).hexdigest()=='30f46fb21400660dd54f8a381abe975da86bebff7f34897e7c13fbb024f4871f'
    (B/'f4-guest-context.c').write_bytes(ctx)
    os.environ['T2592_CONTEXT_SOURCE']=str(B/'f4-guest-context.c')
    os.environ['T2592_THREADS_SOURCE']=str(S/'scripts/t2039/lift_threads.c')
    names=json.loads((S/'scripts/t2592/operations.json').read_text())
    (B/'math-operations.inc').write_text(''.join('{"'+n+'",LIFT_OP_'+n+'},\n' for n in names.values()))
    original=blob(BASE,'runtime/bare/libm_shims.c').decode()
    # Rename only public reference symbols, retaining every original body/selector.
    public=re.findall(r'^(?:double|int) (\w+)\(',original,re.M)
    ref=original
    for n in public:
        new='reference_math_dispatch_frame' if n=='me1_math_dispatch_frame' else 'reference_'+n
        ref=re.sub(r'\b'+n+r'\b',new,ref)
    (B/'reference.c').write_text(ref)
    commands=[]
    def run(name,cmd,timeout=240):
        commands.append(list(map(str,cmd)))
        q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout)
        (O/(name+'.log')).write_text(q.stdout+q.stderr)
        if q.returncode:raise RuntimeError(name+': '+(q.stdout+q.stderr)[-3000:])
        print(name,'PASS',flush=True)
    inc=['-I'+str(S/'runtime/bare'),'-I'+str(S/'runtime/switch/source'),'-I'+str(B)]
    for cc,label in [('gcc','native'),('aarch64-linux-gnu-gcc','arm')]:
        exe=O/('libm-'+label)
        run('build-libm-'+label,[cc,'-static','-O2','-DT2592_EQUIVALENCE',*inc,S/'tests/hle/libm_test.c',S/'runtime/bare/libm_shims.c',B/'reference.c','-lm','-o',exe])
        if label=='arm':
            with open('/home/icasula/qemu-bank.lock','a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-libm',['qemu-aarch64-static','-cpu','max',exe])
        else:run('native-libm',[exe])
    # T1987 support supplies platform boundaries; cache/body/math/sync are real.
    fixture=(S/'scripts/t1987/cache-fixture.c').read_text().split('int main(void){')[0]
    begin=fixture.index('const char *me1_name_for(');end=fixture.index('\n',begin)
    fixture=fixture[:begin]+'static const char *selected_name;\nstatic unsigned resolve_calls;\nconst char *me1_name_for(uint64_t s){(void)s;resolve_calls++;return selected_name;}'+fixture[end:]
    fixture=fixture.replace('void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}', 'void t2592_nested_trace(void);\nvoid lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;t2592_nested_trace();}')
    fixture+='\n'+(S/'scripts/t2592/cache-main.c').read_text()
    (B/'cache.c').write_text(fixture)
    includes=inc+['-I'+str(S/'scripts/t2039'),'-I'+str(S/'runtime/switch/savedata'),'-I'+str(R/'out/codex-imports/final'),'-I'+str(R/'out/pd3-gen'),'-I'+str(R/'out/lift-gen')]
    flags=['-static','-O2','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE']
    refpointer=ref.replace('extern uint8_t guest[];','extern uint8_t *guest;');(B/'reference-pointer.c').write_text(refpointer)
    for mode in ['off','on']:
        # OFF is the exact F4 string implementation and old route/body.
        text=(S/'scripts/t2039/sw_libc_shims.c').read_text() if mode=='on' else blob(BASE,'scripts/t2039/sw_libc_shims.c').decode()
        text='extern long host_sh_call(unsigned long,unsigned long*);\n'+text.replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
        (B/(mode+'-shim.c')).write_text(text)
        math=(S/'runtime/bare/libm_shims.c').read_text() if mode=='on' else original
        (B/(mode+'-math.c')).write_text(math.replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"'))
        exe=O/('cache-'+mode)
        files=[B/'cache.c',B/'reference-pointer.c',B/(mode+'-shim.c'),B/(mode+'-math.c')]+[S/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','sync','heap','heap_core','equeue','videoout']]
        run('build-cache-'+mode,['aarch64-linux-gnu-gcc',*flags,*includes,*(['-DTEST_CANDIDATE'] if mode=='on' else []),*files,'-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',exe])
        with open('/home/icasula/qemu-bank.lock','a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-cache-'+mode,['qemu-aarch64-static','-cpu','max',exe])
    # Copy the generated include alongside the reentry sources if needed later.
    with open('/home/icasula/qemu-bank.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        run('reentry',['python3',S/'tests/hle_reentry/run.py',O/'reentry',R/'out/codex-imports/final'],timeout=240)
    assert all(sha(S/x['path'])==x['sha256'] for x in identity)
    (O/'receipt.json').write_text(json.dumps(dict(status='PASS',commit=a.commit,base=BASE,sources=identity,commands=commands,artifacts={str(x.relative_to(O)):sha(x) for x in O.rglob('*') if x.is_file()},limits=['QEMU/native equivalence does not measure Thor performance.','Existing mathematical algorithms/undefined-domain behavior retained.','Platform provider boundaries supplied by T1987 fixture; real dispatch/cache/body/sync and math.']),indent=2))
    print('T2592 PASS',flush=True)

if __name__=='__main__':main()
