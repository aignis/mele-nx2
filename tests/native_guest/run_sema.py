"""C1/C2 sema contracts. Usage: python3 tests/native_guest/run_sema.py <fresh-output>.
Exit 0 only if every case matches the upstream contract; against the current
runtime the expected outcome is a reproduced failure (exit 1)."""
from pathlib import Path
import subprocess, json, sys, resource, hashlib, time
r = Path(__file__).resolve().parents[2]
s = r / 'runtime/switch/source'
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=False)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
# Same libc_shims host preparation as tests/native_guest/run.py.
raw = (r / 'runtime/bare/libc_shims.c').read_text().replace('extern uint8_t guest[];', 'extern uint8_t *guest;')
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
subprocess.run([p + 'gcc', '-c', '-I' + str(r / 'runtime/bare'), str(r / 'runtime/bare/threads.S'), '-o', str(out / 'threads.o')], check=True)
cmd = [p + 'gcc', '-static', '-no-pie', '-O2', '-g', '-pthread', '-fshort-wchar', '-DLIFT_SYNC_CHECKS', '-DME1_HOST_BENCH', '-DME1_SERVICE_TEST',
       '-Wl,--wrap=pthread_cond_wait','-Wl,--wrap=pthread_cond_timedwait', '-I' + str(s), '-I' + str(r / 'runtime/bare'),
       str(r / 'tests/native_guest/sema_contract.c'), str(out / 'libc.c'), str(out / 'threads.o'), str(s / 'lift_equeue.c'), str(s / 'lift_sync.c'),
       str(r / 'runtime/bare/guest_context.c'), str(r / 'runtime/bare/guest_context.S'), str(r / 'runtime/bare/guest_call.S'), str(s / 'lift_spin_yield.S'),
       '-o', str(out / 'sema_contract')]
b = subprocess.run(cmd, capture_output=True, text=True); (out / 'build.log').write_text(b.stdout + b.stderr)
assert b.returncode == 0, b.stderr
while subprocess.run(['pgrep', '-x', 'qemu-aarch64-st'], stdout=subprocess.DEVNULL).returncode == 0: time.sleep(2)
res = []
cases = sys.argv[2].split(',') if len(sys.argv) > 2 else ['cancel', 'signal2', 'need2', 'regress', 'coop']
for case in cases:
    for i in range(3):
        env = [] if case == 'coop' else ['-E', 'ME1_NATIVE_THREADS=1']   # coop: cooperative runtime mode
        run = ['qemu-aarch64-static', '-cpu', 'max'] + env + [str(out / 'sema_contract'), case]
        q = subprocess.run(run, capture_output=True, text=True, timeout=60)
        (out / f'{case}{i}.log').write_text(q.stdout + q.stderr)
        checks = [l for l in q.stdout.splitlines() if l.startswith('CHECK')]
        failed = [c for c in checks if c.endswith('FAIL')]
        res.append(dict(case=case, run=i, rc=q.returncode, checks=checks, failed=failed, setup=[l for l in q.stdout.splitlines() if l.startswith('SETUP')]))
        print(case, i, q.returncode, '; '.join(failed) or 'all PASS', flush=True)
names = ['tests/native_guest/sema_contract.c', 'tests/native_guest/run_sema.py', 'runtime/bare/libc_shims.c', 'runtime/switch/source/lift_threads.c']
src = {n: hashlib.sha256((r / n).read_bytes()).hexdigest() for n in names}
(out / 'results.json').write_text(json.dumps(dict(command=cmd, sources=src, binary_sha256=hashlib.sha256((out / 'sema_contract').read_bytes()).hexdigest(), results=res), indent=2))
sys.exit(0 if all(x['rc'] == 0 for x in res) else 1)
