"""devkitA64 ISA audit of lift_threads.c and the Switch libc_shims copy (no link/NRO).
Usage: python3 audit_switch.py <repo> <fresh-out>"""
from pathlib import Path
import subprocess, sys, json, re, hashlib
r = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=False)
s = r / 'runtime/switch/source'; prefix = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
# Same transformation as Makefile.runtime-lift sw_libc_shims.c (IO_HLE off).
raw = (r / 'runtime/bare/libc_shims.c').read_bytes().decode('utf-8-sig').replace('extern uint8_t guest[];', 'extern uint8_t *guest;')
a = raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {'); depth = 0
for i in range(raw.index('{', a), len(raw)):
    if raw[i] == '{': depth += 1
    elif raw[i] == '}':
        depth -= 1
        if not depth: z = i + 1; break
raw = raw[:a] + 'extern int64_t nro_sh_call(uint64_t op, uint64_t *block);\nstatic int64_t sh_call(uint64_t op, uint64_t *block) { return nro_sh_call(op, block); }\n' + raw[z:]
raw = '#include <stdint.h>\n#include <string.h>\n' + raw
raw = subprocess.run(['sed', '-f', str(r / 'runtime/host/host_libc_patch.sed')], input=raw, capture_output=True, text=True, check=True).stdout
raw = '#define ME1_HOST_ROOT "sdmc:/me1/ME1/"\n' + raw
(out / 'sw_libc_shims.c').write_text(raw)
rows = []
for name, src in [('lift_threads', s / 'lift_threads.c'), ('sw_libc_shims', out / 'sw_libc_shims.c')]:
    obj = out / (name + '.o')
    cmd = [prefix + 'gcc', '-O2', '-g', '-Wall', '-ffunction-sections', '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-D__SWITCH__',
           '-DLIFT_NOLOG', '-I/opt/devkitpro/libnx/include', '-I' + str(s), '-I' + str(r / 'runtime/bare'), '-c', str(src), '-o', str(obj)]
    p = subprocess.run(cmd, capture_output=True, text=True); (out / (name + '-build.log')).write_text(p.stdout + p.stderr)
    assert p.returncode == 0, (name, p.stderr[-3000:])
    dis = subprocess.check_output([prefix + 'objdump', '-d', str(obj)], text=True); (out / (name + '.dis')).write_text(dis)
    forbidden = {n: len(re.findall(r'\b' + n + r'\b', dis, re.I)) for n in ['axflag', 'xaflag', 'cntvct_el0', 'gcspr_el0', 'tpidr2_el0']}
    forbidden['mrs_tpidr_el0'] = len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b', dis, re.I))
    warnings = [l for l in (p.stdout + p.stderr).splitlines() if 'warning:' in l]
    rows.append(dict(name=name, source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(), object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),
                     forbidden=forbidden, warnings=len(warnings), command=cmd))
    print(name, 'FORBIDDEN' if any(forbidden.values()) else 'clean', forbidden, 'warnings', len(warnings), flush=True)
(out / 'manifest.json').write_text(json.dumps(rows, indent=2) + '\n')
sys.exit(1 if any(any(x['forbidden'].values()) for x in rows) else 0)
