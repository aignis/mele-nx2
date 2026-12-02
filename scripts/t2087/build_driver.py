"""Build the isolated Switch writer with the effective F0 recipe and receipts."""
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

root = Path('/mnt/v/masseffect/me1-sw2')
commit = sys.argv[1]
tmp = Path('/tmp/me1-build/t2087') / commit[:8]
snapshot = tmp / 'source'
out = root / 'out/t2087-light-bridge' / commit[:8]
out.mkdir(parents=True, exist_ok=True)
snapshot.mkdir(parents=True, exist_ok=True)
archive = subprocess.check_output(['git', 'archive', commit, 'runtime', 'scripts'], cwd=root)
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
    tar.extractall(snapshot, filter='data')
units = json.loads((root / 'out/t1958-rebuild/replay-plan.json').read_text())['units']
unit = next(u for u in units if u['unit'] == 'sw_gnm_driver.o')
recipe = unit['command'].replace('/tmp/me1-build/t1958/final-src', str(snapshot))
lines = recipe.splitlines()
index = next(i for i, line in enumerate(lines) if line.startswith('aarch64-none-elf-gcc '))
generation = '\n'.join(lines[:index])
cmd = shlex.split(lines[index])
cmd[0] = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
cmd += ['-mgeneral-regs-only', '-fno-tree-loop-distribute-patterns']
source = tmp / 'sw_gnm_driver.c'
obj = out / 'sw_gnm_driver.o'
dep = tmp / 'driver.d'
cmd[cmd.index('-c') + 1] = str(source)
cmd[cmd.index('-o') + 1] = str(obj)
cmd += ['-MF', str(dep)]
spec = dict(name='effective-switch-gnm-generation',
            script=dict(git_path='scripts/patch_pm4_driver.py', local_path=str(snapshot / 'scripts/patch_pm4_driver.py')),
            inputs=[dict(git_path=p, local_path=str(snapshot / p)) for p in
                    ['runtime/bare/gnm/gnm_driver.c', 'runtime/host/host_timer_patch.sed',
                     'runtime/switch/Makefile.runtime-lift']],
            outputs=[str(source)], command=['bash', '-c', generation])
specpath = tmp / 'transform.json'
specpath.write_text(json.dumps(spec))
wrapped = [sys.executable, str(snapshot / 'scripts/t1987/compile_with_receipt.py'),
           '--object', str(obj), '--output-receipt', str(out / 'compile.json'),
           '--source-repo', str(root), '--source-commit', commit,
           '--generated-source', str(source), '--transform-spec', str(specpath),
           '--depfile', str(dep), '--depfile-repo-root', str(snapshot), '--', *cmd]
p = subprocess.run(wrapped, cwd=tmp, text=True, capture_output=True)
(out / 'compile.log').write_text(p.stdout + p.stderr)
if p.returncode:
    raise SystemExit(p.stdout + p.stderr)
receipt = json.loads((out / 'compile.json').read_text())
for entry in receipt['sources'] + receipt['headers']:
    if entry.get('origin') != 'generated':
        assert entry['git_blob_sha256'] == entry['sha256_before'] == entry['sha256_after'], entry['local_path']
print('PASS_COMPILE_SOURCE_BLOBS', commit, obj)
subprocess.run([sys.executable, str(snapshot / 'scripts/t2087/audit_chain.py'),
                '--object', str(obj), '--root', 'me1_gnm_packet_dispatch',
                '--output', str(out / 'packet-chain.json')], check=True)
