"""Negative controls against the actual native producer, not a duplicate parser."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

build, hosrun = map(lambda p: Path(p).resolve(), sys.argv[1:])
wire = (build/'sdmc/miss-code.me1req').read_bytes()
assert wire[:8] == b'ME1REQ03'
body = wire[72:]
pos = 0
def u32():
    global pos
    v, = struct.unpack_from('<I', body, pos); pos += 4; return v
def string():
    global pos
    n = u32(); start = pos; pos += n; return start, n
target, contract = string(), string()
meta = pos; pos += 28+16
string(); string()
runtime_count = pos
n = u32(); pos += n
n = u32(); pos += n
user_data = pos; pos += 64
regs_count = pos; n = u32(); pos += n*4
resources = string(); flat = string(); reads_count = pos; count = u32()
assert count > 0
first_read_size = pos+8

def changed_byte(offset):
    b = bytearray(body); b[offset] ^= 1; return b
def number(offset, value):
    b = bytearray(body); struct.pack_into('<I', b, offset, value); return b
def seal(b):
    return b'ME1REQ03'+hashlib.sha256(b).hexdigest().encode()+b

cases = [
    ('contract', seal(changed_byte(contract[0])), 'request translator contract'),
    ('destination', seal(changed_byte(target[0])), 'request destination ABI'),
    ('incomplete', seal(number(meta+4, 0)), 'request incomplete evidence'),
    ('runtime-size', seal(number(runtime_count, 1)), 'request runtime ABI size'),
    ('register-limit', seal(number(regs_count, 65537)), 'request register limit'),
    ('user-data', seal(changed_byte(user_data)), 'request descriptor/register disagreement'),
    ('read-limit', seal(number(first_read_size, 1048577)), 'request read range'),
    ('missing-read', seal(body[:reads_count]+struct.pack('<I', 0)), 'probe_uncaptured_read'),
    ('functional-reference', seal(changed_byte(resources[0])), 'request functional resource/flatbuf mismatch'),
    ('flat-reference', seal(changed_byte(flat[0])), 'request functional resource/flatbuf mismatch'),
    ('truncated', wire[:-1], 'request integrity'),
    ('corrupt', wire[:-1]+bytes([wire[-1]^1]), 'request integrity'),
]
shutil.copyfile(build/'sdmc/shaders-switch.me1spk', build/'verified-package.me1spk')
results = []
for name, data, expected in cases:
    sd = build/'faults'/name/'sdmc'
    (sd/'switch').mkdir(parents=True, exist_ok=True); (sd/'requests').mkdir(exist_ok=True)
    shutil.copyfile(build/'producer-probe.nro', sd/'switch/probe.nro')
    (sd/'requests/bad.me1req').write_bytes(data); (sd/'requests.txt').write_bytes(b'bad.me1req\n')
    proc = subprocess.run(['qemu-aarch64-static', '-L', '/usr/aarch64-linux-gnu', str(hosrun),
                           '--sdmc', str(sd), str(sd/'switch/probe.nro')],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          env={**os.environ, 'HOS_LOG_LEVEL':'info'}, timeout=60)
    (sd.parent/'hosrun.txt').write_bytes(proc.stdout)
    result = (sd/'producer.txt').read_text()
    if 'NATIVE_PACKAGE_PASS' in result or 'NATIVE_PACKAGE_FAIL' not in result or expected not in result:
        raise RuntimeError(f'{name}: unexpected result {result[-1000:]}')
    if (sd/'shaders-switch.me1spk').exists():
        raise RuntimeError(f'{name}: partial package left behind')
    results.append({'case':name, 'expected':expected, 'result':result.splitlines()[-1],
                    'sha256':hashlib.sha256(data).hexdigest()})
(build/'request-faults.json').write_text(json.dumps(results,indent=2)+'\n')
print(f'SHADER_REQUEST_FAULTS_PASS native_producer_controls={len(results)} partial_packages=0 functional_checks=retained')
