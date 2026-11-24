#!/usr/bin/env python3
"""Compile the real f952 buffer.cpp and test real UniqueBuffer with a counting VMA boundary."""
import argparse, hashlib, json, shlex, subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument('--compile-commands', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--expect-broken', action='store_true', help='require the known baseline failures')
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
entries = json.loads(a.compile_commands.read_text())
entry = next(e for e in entries if e['file'].endswith('/video_core/buffer_cache/buffer.cpp'))
source = Path(entry['file'])
header = source.with_suffix('.h')
expected = 'ffefc98b0a543fa88d28b87cfd8fb1867ca8d2b9ff5a8365a213276a5b0c0aa2'
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
header_hash = hashlib.sha256(header.read_bytes()).hexdigest()
if a.expect_broken and (source_hash != expected or header_hash != '056a9848da7b6837eea1612958a0c95b4d89937e6b9ebdff41adfffae07d003b'):
    raise SystemExit('unexpected f952 buffer.cpp; review before using this baseline')
base = shlex.split(entry['command'])
o = base.index('-o'); del base[o:o+2]
c = base.index('-c'); del base[c:c+2]
flags = base[1:] + ['-O0', '-ffunction-sections', '-fdata-sections']
compiler = base[0]
def run(name, cmd, cwd=None):
    result = subprocess.run(cmd, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (a.out / (name + '.log')).write_text('$ ' + shlex.join(cmd) + '\n' + result.stdout + 'exit=' + str(result.returncode) + '\n')
    return result
for name, file in [('buffer', source), ('test', root/'renderer/switch_videocore/tests/unique_buffer_move_regression.cpp')]:
    result=run(name, [compiler, *flags, '-c', str(file), '-o', str(a.out/(name+'.o'))], entry['directory'])
    if result.returncode: raise SystemExit(name + ' compilation failed; see log')
result=run('link', [compiler, '-stdlib=libc++', '-fexperimental-library', '-Wl,--gc-sections', str(a.out/'test.o'), str(a.out/'buffer.o'), '-o', str(a.out/'unique-buffer-test')])
if result.returncode: raise SystemExit('link failed; see log')
if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash or hashlib.sha256(header.read_bytes()).hexdigest() != header_hash:
    raise SystemExit('source or header changed during compilation')
result=run('run', [str(a.out/'unique-buffer-test')])
print('buffer.cpp sha256', hashlib.sha256(source.read_bytes()).hexdigest())
print('buffer.h sha256', hashlib.sha256(header.read_bytes()).hexdigest())
print(result.stdout, end='')
if a.expect_broken:
    expected_lines = ['MOVE_CONSTRUCT_FAIL', 'MOVE_ASSIGN_OCCUPIED_FAIL', 'SELF_MOVE_PASS', 'DESTROY_COUNTS source1=1 source2=1 previous3=0 self4=1', 'BAD_DESTROY_TUPLES=0']
    if result.returncode != 1 or any(line not in result.stdout for line in expected_lines):
        raise SystemExit('baseline differs from expected failures; see run.log')
    print('EXPECTED_BASELINE_FAILURES_REPRODUCED')
elif result.returncode:
    raise SystemExit(result.returncode)
else:
    print('UNIQUE_BUFFER_MOVE_PASS')
