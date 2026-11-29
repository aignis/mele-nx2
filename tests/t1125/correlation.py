"""Verify the run, artifact binding, retained operations and native shader access bounds."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

out = Path('/mnt/v/masseffect/me1-sw2/out')
run = out/'t1123'
delivery = json.loads((out/'t1098/delivery.json').read_text())
for f in json.loads((run/'manifest.sha256.json').read_text())['files']:
    path = run/Path(f['local']).name
    assert path.stat().st_size == f['bytes']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == f['sha256']
log = (run/'t8-fatal.log').read_text()
assert f"build={delivery['identity']}" in log and delivery['input'].startswith('236bec68')
assert 'marker_valid=1 confirmed_out_of_range=0 confirmed=103536 latest=103634' in log
assert 'in_flight=98 recorded=103634 dropped=0 foreign=0' in log
assert 'T1076_WINDOW_TRUNCATED shown=24 in_flight=98' in log
arena, handle = map(int, re.search(r'T661_RANGE .*? bytes=(\d+) vk_buffer=(\d+)',log).groups())
rows = re.findall(r'T1076_ROW role=(\w+) id=1:(\d+) status=ok kind=dispatch submit=31645 .*?'
                  r'dim=(\d+),1,1 .*?cs=00000000d0b46c74 .*?res=(\S+)',log)
assert [int(r[1]) for r in rows] == list(range(103536,103561))
assert [r[0] for r in rows] == ['confirmed']+['window']*24
for _, seq, groups, desc in rows:
    resources = re.findall(r'([0-9a-f]+):([0-9a-f]+)\+([0-9a-f]+)',desc)
    assert len(resources) == 3
    for i,(h,address,length) in enumerate(resources):
        assert int(h,16) == handle and int(address,16)+int(length,16) <= arena
        assert int(length,16) == (0x480 if i == 0 else int(groups)*64*4)

cache = Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid')
module = cache/'0x00000000d0b46c74_0.spv'
with TemporaryDirectory() as tmp:
    raw = Path(tmp)/'shader.spv'
    raw.write_bytes(module.read_bytes()[88:])
    tools = Path('/home/icasula/e3-t480-tools/usr/bin')
    subprocess.run([tools/'spirv-val','--target-env','vulkan1.3',raw],check=True)
    asm = subprocess.check_output([tools/'spirv-dis',raw],text=True)
    assert 'LocalSize 64 1 1' in asm and asm.count('OpStore ') == 1
    assert 'OpUGreaterThanEqual' in asm and 'OpUGreaterThan ' in asm
    assert 'OpControlBarrier' not in asm and 'OpMemoryBarrier' not in asm
print('90: 25 retained dispatches, 75 in-arena spans, 74 missing rows; reference module validates')
