"""Pinned production ARM bridge reference; compare a future C++ case's JSONL trace."""
from pathlib import Path
import argparse, subprocess, tarfile, io, json, hashlib, shutil, os
PINS={'f4':'78bccea1a44dcc4dace7dab085b6bc7b8483690f','t2592':'1327ce31232a0732fcbafe3d5c27363252d86aa6'}

def compare(reference,candidate):
    a=[json.loads(x) for x in Path(reference).read_text().splitlines()]
    b=[json.loads(x) for x in Path(candidate).read_text().splitlines()]
    for i in range(max(len(a),len(b))):
        left=a[i] if i<len(a) else None;right=b[i] if i<len(b) else None
        if left!=right:return {'status':'DIVERGENCE','event_index':i,'reference':left,'candidate':right}
    return {'status':'MATCH','events':len(a)}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--cpp-trace',type=Path);ap.add_argument('--compare-reference',type=Path);args=ap.parse_args()
    if args.compare_reference:
        if not args.cpp_trace:ap.error('--cpp-trace required with --compare-reference')
        result=compare(args.compare_reference,args.cpp_trace);print(json.dumps(result));raise SystemExit(0 if result['status']=='MATCH' else 1)
    if not args.out:ap.error('--out required for bank execution')
    import fcntl
    r=Path('/mnt/v/masseffect/me1-sw2');out=args.out;out.mkdir(parents=True,exist_ok=False)
    g=['git','--git-dir='+str(r/'.git')];alltraces={};receipt={'task':'T2880','pins':PINS,'runs':{},'limits':['Directed production bridge/dispatcher QEMU fixture, not full game or scheduler execution. HLE leaf provider and guest callback bodies are test supplied. C++ execution is pending until E1 supplies the same fixture entry; no ARM fallback.','FS is a seeded register pattern, not a dereferenced guest TLS block. This case does not exercise real fiber switching.', 'Trace compares guest-visible entry/return order, saved RSP/FS, integer/FP bit channels and callback result. Existing 800-byte architectural snapshots assert actual caller register/stack restoration. Host pointers excluded.']}
    for name,pin in PINS.items():
        work=Path('/tmp/me1-build/t2880')/out.name/name;work.mkdir(parents=True,exist_ok=False);source=work/'source';source.mkdir()
        archive=subprocess.check_output([*g,'archive',pin,'runtime','tests/hle_reentry','tests/spin_yield','scripts/t2039/lift_threads.c'])
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:tar.extractall(source,filter='data')
        receipt['runs'][name]={'archive_sha256':hashlib.sha256(archive).hexdigest(),'transformations':['test-only JSONL trace hooks in contract.c; production runtime unchanged']}
        runner=source/'tests/hle_reentry/run.py'
        runner.write_bytes(subprocess.check_output([*g,'show',PINS['t2592']+':tests/hle_reentry/run.py']))
        runner.write_text(runner.read_text().replace("['git','show',","['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',"))
        receipt['runs'][name]['harness_commit']=PINS['t2592']
        ctx=subprocess.check_output([*g,'show','9939926b:scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c'])
        (work/'frozen-context.c').write_bytes(ctx)
        receipt['runs'][name]['context_source']='9939926b:scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c'
        receipt['runs'][name]['context_sha256']=hashlib.sha256(ctx).hexdigest()
        receipt['runs'][name]['quota_source']='scripts/t2039/lift_threads.c (same T2592 bank recipe)'
        receipt['runs'][name]['environment']={'T2592_CONTEXT_SOURCE':str(work/'frozen-context.c'),'T2592_THREADS_SOURCE':str(source/'scripts/t2039/lift_threads.c')}
        (out/(name+'-frozen-context.c')).write_bytes(ctx)
        p=source/'tests/hle_reentry/contract.c'
        text=subprocess.check_output([*g,'show',PINS['t2592']+':tests/hle_reentry/contract.c']).decode()
        receipt['runs'][name]['fixture_commit']=PINS['t2592']
        if name=='f4':
            text=text.replace('me1_math_dispatch_op(me1_math_resolve("sqrt"),a,&integer,sizeof arena,out)','me1_math_dispatch_frame("sqrt",a,&integer,sizeof arena,out)')
            text=text.replace('r->operation=me1_math_resolve(n);','(void)n;')
            receipt['runs'][name]['transformations'].append('common T2592 fixture invokes F4 string math entry; route provider remains synthetic test HLE')
        trace='''static unsigned trace_seq;
static void trace_event(const char *event,const char *name,const uint64_t *a,uint64_t value,uint64_t fp_set,uint64_t fp_bits){
 printf("TRACE {\\"seq\\":%u,\\"mode\\":%u,\\"event\\":\\"%s\\",\\"name\\":\\"%s\\",\\"depth\\":%u,\\"rsp\\":\\"%016llx\\",\\"fs\\":\\"%016llx\\",\\"rdi\\":\\"%016llx\\",\\"value\\":\\"%016llx\\",\\"fp_set\\":%llu,\\"fp_bits\\":\\"%016llx\\"}\\n",trace_seq++,outer_mode,event,name,depth,(unsigned long long)a[7],(unsigned long long)a[18],(unsigned long long)a[5],(unsigned long long)value,(unsigned long long)fp_set,(unsigned long long)fp_bits);
}
'''
        text=text.replace('uint64_t hle_dispatch_frame(',trace+'uint64_t hle_dispatch_frame(',1)
        text=text.replace('live_args[index]=a;','trace_event("enter",name,a,0,0,0);\n live_args[index]=a;')
        text=text.replace('check(ret==(outer?0x6543u:0u),','trace_event("callback-return",name,a,ret,0,0);\n  check(ret==(outer?0x6543u:0u),')
        text=text.replace('depth--;return result;','trace_event("return",name,a,result,out->fp_set,out->fp_bits);\n depth--;return result;')
        p.write_text(text)
        cmd=['python3',str(source/'tests/hle_reentry/run.py'),str(work/'bank'),str(r/'out/codex-imports/final')]
        with open('/home/icasula/qemu-bank.lock','a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            env=dict(os.environ,T2592_CONTEXT_SOURCE=str(work/'frozen-context.c'),T2592_THREADS_SOURCE=str(source/'scripts/t2039/lift_threads.c'))
            q=subprocess.run(cmd,capture_output=True,text=True,timeout=240,env=env)
        (out/(name+'-run.log')).write_text(q.stdout+q.stderr)
        if q.returncode:raise RuntimeError(name+': '+q.stdout[-1000:]+q.stderr[-1000:])
        shutil.copytree(work/'bank',out/name)
        log=(work/'bank/positive.log').read_text();rows=[json.loads(x[6:]) for x in log.splitlines() if x.startswith('TRACE ')]
        assert len(rows)==16,(name,len(rows))
        assert [x['event'] for x in rows[:8]]==['enter','enter','enter','return','callback-return','return','callback-return','return']
        assert [x['name'] for x in rows[:8]]==['outer','inner','leaf','leaf','inner','inner','outer','outer']
        tracepath=out/(name+'-trace.jsonl');tracepath.write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows));alltraces[name]=tracepath
        receipt['runs'][name].update({'status':'PASS','events':len(rows),'command':cmd,'trace_sha256':hashlib.sha256(tracepath.read_bytes()).hexdigest()})
    receipt['f4_vs_t2592']=compare(alltraces['f4'],alltraces['t2592']);assert receipt['f4_vs_t2592']['status']=='MATCH'
    receipt['cpp']=compare(alltraces['t2592'],args.cpp_trace) if args.cpp_trace else {'status':'PENDING_E1_ENTRY'}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt['f4_vs_t2592']),json.dumps(receipt['cpp']))
if __name__=='__main__':main()
