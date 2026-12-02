"""Exercise the actual generator and sealed-table migration, including idempotence."""
from pathlib import Path
import subprocess,sys,fcntl,hashlib,json
root=Path(sys.argv[1]);tmp=Path('/tmp/me1-build/t1999');out=Path('/mnt/v/masseffect/me1-sw2/out/t1999-terminal-counters');here=root/'scripts/t1999'
def run(n,cmd,**kw):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,**kw);(out/(n+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-2000:]);return p.stdout
lift=tmp/'lookup-input';lift.mkdir(exist_ok=True);(lift/'test.s').write_text('.globl _fn_0x10\n.globl _fn_0x20\n')
gen=tmp/'lookup-gen'
run('lookup-generate',[sys.executable,root/'tools/gen_dispatch_table.py',lift,gen])
current=(gen/'dispatch_gen.c').read_bytes()
patch=root/'scripts/patch_dispatch_counter.py'
assert run('lookup-idempotent',[sys.executable,patch],input=current)==current
old=Path('/tmp/me1-build/t1958/final-src/out/lift-gen/dispatch_gen.c').read_bytes()
migrated=run('lookup-migrate',[sys.executable,patch],input=old)
assert old.split(b'unsigned long recomp_lookup_calls;')[0]==migrated.split(b'_Thread_local unsigned long recomp_lookup_calls;')[0]
assert run('lookup-migrate-idempotent',[sys.executable,patch],input=migrated)==migrated
former=b'''    unsigned long calls = __atomic_add_fetch(&recomp_lookup_calls, 1, __ATOMIC_RELAXED);
    if (__atomic_load_n(&recomp_sample_enabled, __ATOMIC_RELAXED) && (calls & 0xFFFFul) == 0)
        recomp_note_target(rip, calls);'''
original=b'''    recomp_lookup_calls++;
    if (recomp_sample_enabled && (recomp_lookup_calls & 0xFFFFul) == 0)
        recomp_note_target(rip, recomp_lookup_calls);'''
assert run('lookup-atomic-migrate',[sys.executable,patch],input=old.replace(original,former))==migrated
bad=subprocess.run([sys.executable,str(patch)],input=b'unknown',capture_output=True);assert bad.returncode!=0
exe=tmp/'lookup'
run('lookup-build',['aarch64-linux-gnu-gcc','-static','-O2','-pthread',gen/'dispatch_gen.c',here/'lookup.c','-o',exe])
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);print(run('lookup-qemu',['qemu-aarch64-static',exe]).decode())
(out/'lookup-transform.json').write_text(json.dumps({'sealed_input_sha256':hashlib.sha256(old).hexdigest(),'migrated_sha256':hashlib.sha256(migrated).hexdigest(),'entries_byte_identical':True,'atomic_and_plain_inputs':True,'idempotent':True,'unknown_rejected':True},indent=2)+'\n')
