"""Real semaphore HLE contracts. Default: AArch64/QEMU; --tsan: native Clang.
--source-ref 62af2954 --expect-race builds the old runtime for the negative
control; no suppression or substitute semaphore implementation is used."""
from pathlib import Path
import subprocess, json, sys, resource, hashlib, time, argparse, os, re
r = Path(__file__).resolve().parents[2]
s = r / 'runtime/switch/source'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
parser.add_argument('cases', nargs='?')
parser.add_argument('--tsan', action='store_true')
parser.add_argument('--source-ref')
parser.add_argument('--expect-race', action='store_true')
opts = parser.parse_args()
if opts.expect_race and not opts.tsan: parser.error('--expect-race requires --tsan')
out = opts.output; out.mkdir(parents=True, exist_ok=False)
def source(name):
    return subprocess.check_output(['git','show',opts.source_ref+':'+name],cwd=r,text=True) if opts.source_ref else (r/name).read_text()
(out/'source').mkdir()
(out/'source/lift_threads.c').write_text(source('runtime/switch/source/lift_threads.c'))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
# Same libc_shims host preparation as tests/native_guest/run.py.
raw = source('runtime/bare/libc_shims.c').replace('extern uint8_t guest[];', 'extern uint8_t *guest;')
a = raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {'); depth = 0
for i in range(raw.index('{', a), len(raw)):
    if raw[i] == '{': depth += 1
    elif raw[i] == '}':
        depth -= 1
        if not depth: z = i + 1; break
raw = raw[:a] + 'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b); }\n' + raw[z:]
raw = subprocess.run(['sed', '-f', str(r / 'runtime/host/host_libc_patch.sed')], input=raw, capture_output=True, text=True, check=True).stdout
raw = raw.replace('cntpct_el0', 'cntvct_el0')
(out / 'libc.c').write_text(raw)
p = 'aarch64-linux-gnu-'
if not opts.tsan:
    subprocess.run([p + 'gcc', '-c', '-I' + str(r / 'runtime/bare'), str(r / 'runtime/bare/threads.S'), '-o', str(out / 'threads.o')], check=True)
cmd = [('clang-19' if opts.tsan else p+'gcc'), '-O2', '-g', '-pthread', '-fshort-wchar', '-DLIFT_SYNC_CHECKS', '-DME1_HOST_BENCH', '-DME1_SERVICE_TEST',
       '-Wl,--wrap=pthread_cond_wait','-Wl,--wrap=pthread_cond_timedwait', '-I'+str(out/'source'), '-I' + str(s), '-I' + str(r / 'runtime/bare'),
       str(r / 'tests/native_guest/sema_contract.c'), str(out / 'libc.c'), str(s / 'lift_equeue.c'), str(s / 'lift_sync.c'), str(r/'runtime/bare/guest_context.c')]
if opts.tsan:
    cmd += ['-fsanitize=thread','-fno-omit-frame-pointer','-DSEMA_TSAN_HOST']
else:
    cmd += ['-static','-no-pie',str(out/'threads.o'),str(r/'runtime/bare/guest_context.S'),str(r/'runtime/bare/guest_call.S'),str(s/'lift_spin_yield.S')]
if 'sema_changed' in (out/'source/lift_threads.c').read_text(): cmd += ['-DWAKE_OLD_GLOBAL']
cmd += ['-o',str(out/'sema_contract')]
b = subprocess.run(cmd, capture_output=True, text=True); (out / 'build.log').write_text(b.stdout + b.stderr)
assert b.returncode == 0, b.stderr
if not opts.tsan:
    while subprocess.run(['pgrep','-x','qemu-aarch64-st'],stdout=subprocess.DEVNULL).returncode == 0: time.sleep(2)
res = []
cases = opts.cases.split(',') if opts.cases else (['race','storm'] if opts.tsan else ['cancel','signal2','need2','regress','snapshot','esrch','storm','backoff','coop'])
for case in cases:
    for i in range(3):
        env = os.environ.copy()
        env.pop('ME1_NATIVE_THREADS',None)
        if case != 'coop': env['ME1_NATIVE_THREADS']='1'
        if opts.tsan: env['TSAN_OPTIONS']='halt_on_error=0:exitcode=66'
        run = ([] if opts.tsan else ['qemu-aarch64-static','-cpu','max'])+[str(out/'sema_contract'),case]
        q = subprocess.run(run,capture_output=True,text=True,timeout=120,env=env)
        (out/f'{case}{i}.log').write_text(q.stdout+q.stderr)
        checks = [l for l in q.stdout.splitlines() if l.startswith('CHECK')]
        failed = [c for c in checks if c.endswith('FAIL')]
        warnings = len(re.findall(r'WARNING: ThreadSanitizer: data race',q.stderr))
        expected = (q.returncode==66 and warnings>0 and 'sema_current_priority' in q.stderr and 'CASE race PASS' in q.stdout) if opts.expect_race else (q.returncode==0 and not warnings and not failed)
        res.append(dict(case=case,run=i,rc=q.returncode,checks=checks,failed=failed,tsan_races=warnings,expected=expected,setup=[l for l in q.stdout.splitlines() if l.startswith('SETUP')]))
        print(case,i,q.returncode,'TSAN races',warnings,'PASS' if expected else 'FAIL',flush=True)
names = ['tests/native_guest/sema_contract.c','tests/native_guest/run_sema.py','runtime/bare/libc_shims.c','runtime/switch/source/lift_threads.c']
src = {n:hashlib.sha256((r/n).read_bytes()).hexdigest() for n in names}
(out/'results.json').write_text(json.dumps(dict(command=cmd,source_ref=opts.source_ref,sources=src,runtime_input_sha256=hashlib.sha256((out/'source/lift_threads.c').read_bytes()).hexdigest(),shim_input_sha256=hashlib.sha256((out/'libc.c').read_bytes()).hexdigest(),binary_sha256=hashlib.sha256((out/'sema_contract').read_bytes()).hexdigest(),tsan=opts.tsan,expect_race=opts.expect_race,results=res),indent=2))
sys.exit(0 if all(x['expected'] for x in res) else 1)
