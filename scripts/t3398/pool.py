"""T3417 bounded pool/vtable/completion proof; same CLI as lifetime.py."""
import json
import re
import runpy
import struct
from pathlib import Path

life = runpy.run_path(str(Path(__file__).with_name('lifetime.py')))
base = life['base']
root, sha = base['root'], base['sha']
units = life['units'].copy()
for chunk, folder in [('139', 't2416-io-counter-acquire'), ('369', 't2407-worker-order')]:
    rel = f'out/{folder}/code_{chunk}.s'
    obj = f'out/{folder}/code_{chunk}.o'
    data = (root / rel).read_bytes()
    receipt = base['read'](f'out/{folder}/compile.json')
    assert sha(data) == receipt['sources'][0]['sha256_before'] == receipt['sources'][0]['sha256_after']
    assert sha((root / obj).read_bytes()) == base['selection']['/mnt/v/masseffect/me1-sw2/' + obj]
    assert sha((root / obj).read_bytes()) == receipt['object']['sha256']
    assert 'LOAD /mnt/v/masseffect/me1-sw2/' + obj in (root / 'out/t2592-thor-01/thor.map').read_text()
    units[chunk] = dict(source=rel, source_sha256=sha(data), object=obj,
                        object_sha256=sha((root / obj).read_bytes()))

functions = {}
for chunk, names in {
 '135': ['6a23d0', '6a4c50'], '139': ['6dae70'], '151': ['791000'],
 '152': ['7af940'], '153': [],
 '369': ['163f630', '163f170', '163f420', '163f490']}.items():
    if not names: continue
    source = (root / units[chunk]['source']).read_text()
    for fn in names:
        text = source.split('_fn_0x' + fn + ':', 1)[1].split('.globl', 1)[0]
        functions[fn] = dict(text=text, instructions=dict(re.findall(r'// (0x[0-9a-f]+): ([^\n]+)', text)))

# The queue-removal method shares T2354 code_153 with other pool methods.
rel, obj = 'out/t2354-f41/sources/code_153.s', 'out/t2354-f41/thor/code_153.o'
data = (root / rel).read_bytes()
assert sha(data) == base['read']('out/t2354-f41/compile-receipts/code_153.json')['sources'][0]['sha256_before']
assert sha((root / obj).read_bytes()) == base['selection']['/mnt/v/masseffect/me1-sw2/' + obj]
assert 'LOAD /mnt/v/masseffect/me1-sw2/' + obj in (root / 'out/t2592-thor-01/thor.map').read_text()
units['153'] = dict(source=rel, source_sha256=sha(data), object=obj, object_sha256=sha((root / obj).read_bytes()))
for chunk in ('135', '151', '152', '153'):
    assert units[chunk]['object_sha256'] == base['read'](f'out/t2354-f41/compile-receipts/code_{chunk}.json')['object']['sha256']
text = data.decode().split('_fn_0x7afc50:', 1)[1].split('.globl', 1)[0]
functions['7afc50'] = dict(text=text, instructions=dict(re.findall(r'// (0x[0-9a-f]+): ([^\n]+)', text)))

checks = {
 '6a4c50': {'6a4d77': 'LEA RAX, [RIP+0x1d353da]',
  '6a4d7e': 'LEA RSI, [RIP+0x1fd8aeb]', '6a4fa3': 'MOV [RIP+0x1fd88c6], RAX'},
 '791000': {'791148': 'CALL .+15394019',
  '7912db': 'MOV [RAX+0x10], 0x0', '79146a': 'MOV [RAX+0x10], 0x0',
  '7915f9': 'MOV [RAX+0x10], 0x0', '791788': 'MOV [RAX+0x10], 0x0',
  '7924b1': 'MOV [RAX+0x10], 0x0', '7924b9': 'MOV [RAX+0x8], 0x0',
  '792294': 'CMP [RAX+0x8], 0x0', '792298': 'JE .-406',
  '7922a3': 'MOV RDX, [RAX+0x50]', '7922a7': 'MFENCE'},
 '163f630': {'163f773': 'LEA RAX, [RIP+0xd9a99e]', '163f784': 'MOV [R15], RAX',
  '163f7be': 'CALL .-1619', '163f803': 'MOV [RAX+8*RBX], R15'},
 '163f170': {'163f1b5': 'MOV [RDI+0x38], RSI',
  '163f293': 'LEA RDX, [RIP+0x1f6]', '163f2a0': 'MOV RCX, RBX'},
 '7af940': {'7af989': 'MOV R12, [RAX+8*RDI-0x8]',
  '7af991': 'MOV [RBX+0x30], EDI', '7af9c4': 'MOV RSI, R14',
  '7af9c7': 'CALL [RAX+0x20]', '7afa29': 'MOV [RAX+8*R13], R14'},
 '163f420': {'163f42b': 'MOV RBX, [RDI+0x30]', '163f42f': 'MOV R15, RSI',
  '163f446': 'CALL .+7034453', '163f453': 'MOV [R14+0x28], R15',
  '163f467': 'CALL .+7034148', '163f47b': 'JMP [RAX+0x18]'},
 '163f490': {'163f4d7': 'CALL [RAX+0x30]', '163f4da': 'MOV RBX, [R14+0x30]',
  '163f4ef': 'CALL .+7034284', '163f500': 'MOV RDI, [R14+0x28]',
  '163f50c': 'CALL [RAX+0x10]', '163f50f': 'MOV RDI, [R14+0x28]',
  '163f516': 'CALL [RAX+0x20]', '163f519': 'MOV [R14+0x28], 0x0',
  '163f54e': 'CALL .+7033917', '163f55e': 'MOV RDI, [R14+0x38]',
  '163f562': 'MOV RSI, R14', '163f568': 'CALL [RAX+0x38]'},
 '7afc50': {'7afc9c': 'MOV RDI, [R13]', '7afca0': 'MOV R12, [RDI]',
  '7afcbe': 'MOV [R14+0x10], EDI', '7afcf2': 'MOV RAX, [R13]',
  '7afcf9': 'MOV RSI, R12', '7afcfc': 'CALL [RAX+0x20]',
  '7afd5f': 'MOV [RAX+8*RBX], R13'},
 '6dae70': {'6dae70': 'MOV RAX, [RDI+0x10]', '6dae77': 'JE .+9',
  '6dae79': 'LOCK DEC [RAX]', '6dae7f': 'JMP [RAX+0x8]',
  '6dae82': 'MOV EAX, 0x1', '6dae87': 'XCHG [RDI+0x8], EAX', '6dae8a': 'RET'},
 '6a23d0': {'6a27d1': 'MOV [RAX+0x1c], 0x0', '6a27d8': 'CALL .-475149',
  '6a2849': 'RET'}
}
for fn, sites in checks.items():
    for pc, expected in sites.items():
        assert functions[fn]['instructions']['0x' + pc] == expected, (fn, pc)

def block(fn, pc):
    t = functions[fn]['text']
    return re.search(r'// 0x' + pc + r':[^\n]*\n(.*?)(?=\n    //|\Z)', t, re.S).group(1)

vtables = {}
with (root / 'out/wt-yield/out/lift/guest_image.bin').open('rb') as image:
    for addr, expected in {
      0x23da118: [0x163f020, 0x163f0b0, 0x163f170, 0x163f380, 0x163f420, 0x163f480],
      0x23da158: [0x163f590, 0x163f5c0, 0x163f630, 0x7af750, 0x7af940, 0x7afa50, 0x7afb10, 0x7afc50],
      0x2235288: [0x6a2360, 0x6a2370, 0x6a23d0, 0x6a2860, 0x6dae70],
      0x22352e0: [0x6a2c70, 0x6a2cf0, 0x6a2da0, 0x6a2860, 0x6dae70]}.items():
        raw = base['elf_bytes'](addr, 8 * len(expected))
        assert list(struct.unpack('<' + 'Q' * len(expected), raw)) == expected
        image.seek(addr)
        assert image.read(len(raw)) == raw
        vtables[hex(addr)] = [hex(x) for x in expected]

assert 'swpal w19, w17' in block('6dae70', '6dae87')
assert 'ldr w17' in block('791000', '792294')
assert not re.search(r'\b(?:ldar|ldapr|dmb)\b', block('791000', '792294'))
assert 'ldr x22' in block('791000', '7922a3')
assert 'dmb ish' in block('791000', '7922a7')
assert 'bl _fn_0x163f630' in block('791000', '791148')
assert 'bl _fn_0x163f170' in block('163f630', '163f7be')
assert 0x6a4d77 + 7 + 0x1d353da == 0x23da158
assert 0x6a4fa3 + 7 + 0x1fd88c6 == 0x267d870
assert 0x79112f + 7 + 0x1eec73a == 0x267d870
assert 0x163f773 + 7 + 0xd9a99e == 0x23da118
assert 0x163f293 + 7 + 0x1f6 == 0x163f490
for fn, pc in [('163f420', '163f446'), ('163f490', '163f4ef')]:
    assert 'bl _fn_0x1cf4aa0' in block(fn, pc)
for fn, pc in [('163f420', '163f467'), ('163f490', '163f54e')]:
    assert 'bl _fn_0x1cf4990' in block(fn, pc)

for f in functions.values(): del f['text']
out = root / 'out/t3417'
out.mkdir(parents=True, exist_ok=True)
result = dict(task='T3417', status='STATIC_POOL_TARGETS_AND_COMPLETION_RESOLVED_PARENT_ACQUIRE_GAP',
    selected_units=units, asserted_sites=sum(map(len, checks.values())),
    vtables=vtables, functions=functions, checked_sites=checks,
    completion='W+10 is zero for all four W and later rounds: 6dae87 SWPAL release publishes W+8=1 after Run; no further W/B dereference in worker',
    gap='792294 plain LDR observes completion; final cursor snapshot 7922a3 precedes DMB 7922a7. No acquire before that snapshot.',
    publication='Pool+48 lock serializes free-worker/queued-W arrays; worker+30 lock serializes worker+28 handoff. Concrete guest lock calls 1cf4aa0/1cf4990; HLE contract not expanded here.',
    limits=['No runtime or weak-order stress; no global ownership of pointees.',
            'No barrier implementation; N1.4 remains blocked.',
            'Observed release does not establish acquire before final cursor snapshot in current code.'])
(out / 'proof.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(status=result['status'], selected_units=len(units),
                     asserted_sites=result['asserted_sites'], output=str(out / 'proof.json'))))
