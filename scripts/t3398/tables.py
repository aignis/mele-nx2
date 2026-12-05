"""T3423: bounded entry/caller proof for table install/removal; no runtime changes.

Same CLI as audit.py. Historical corpus scan is discovery only; conclusions use
the selected units checked below, and never assert a global absence of callers.
"""
import bisect
import json
import re
import runpy
import struct
from pathlib import Path

base = runpy.run_path(str(Path(__file__).with_name('audit.py')))
root, sha = base['root'], base['sha']
units, functions = {}, {}
names = {'129': ['643e50', '643eb0'], '148': ['769fa0', '76e0c0'],
         '149': ['77d2d0', '7723a0'], '193': ['a2bf30']}
for chunk, fns in names.items():
    rel, obj = f'out/t2354-f41/sources/code_{chunk}.s', f'out/t2354-f41/thor/code_{chunk}.o'
    data = (root / rel).read_bytes()
    receipt = base['read'](f'out/t2354-f41/compile-receipts/code_{chunk}.json')
    assert sha(data) == receipt['sources'][0]['sha256_before']
    assert sha((root / obj).read_bytes()) == receipt['object']['sha256']
    assert sha((root / obj).read_bytes()) == base['selection']['/mnt/v/masseffect/me1-sw2/' + obj]
    assert 'LOAD /mnt/v/masseffect/me1-sw2/' + obj in (root / 'out/t2592-thor-01/thor.map').read_text()
    units[chunk] = dict(source=rel, source_sha256=sha(data), object=obj, object_sha256=sha((root / obj).read_bytes()))
    for fn in fns:
        text = data.decode().split('_fn_0x' + fn + ':', 1)[1].split('.globl', 1)[0]
        functions[fn] = dict(text=text, instructions=dict(re.findall(r'// (0x[0-9a-f]+): ([^\n]+)', text)))

checks = {
 '769fa0': {'769fb7': 'CMP EAX, -0x1', '769fc0': 'TEST [RIP+0x1f544f1], 0x1',
  '769fcd': 'TEST [RIP+0x1f1c5d8], 0x1', '76a011': 'MOV RCX, [RIP+0x1fd44f8]',
  '76a01a': 'MOV [RCX+8*RAX], 0x0'},
 '77d2d0': {'77d2e0': 'CMP ESI, -0x1', '77d2f2': 'MOV RAX, [RIP+0x1fc1217]',
  '77d2fc': 'MOV [RAX+8*RCX], RBX', '77d300': 'MOV [RBX+0x8], R14L'},
 '643e50': {'643e56': 'LEA RAX, [RIP+0x1bef40b]', '643e67': 'MOV [RDI], RAX',
  '643e6e': 'TEST [RDI+0x12], 0x1', '643e72': 'JNE .+42',
  '643ea7': 'JMP .+1204468'},
 '76e0c0': {'76e64e': 'MOV RDI, R12', '76e651': 'MOV ESI, -0x1', '76e664': 'JMP .+60519'},
 '7723a0': {'775874': 'CALL [RAX+0x48]', '77587a': 'CALL .-570591',
  '775883': 'MOV ESI, [RSP+Reg(0)+0x48]', '775887': 'MOV RDI, R15', '77588a': 'CALL .+31297'},
 'a2bf30': {'a2c31e': 'CALL .-2814803', 'a2c326': 'CALL [R13+0x198]',
  'a2c32d': 'MOV RDI, R14', 'a2c330': 'MOV ESI, -0x1', 'a2c335': 'CALL .-2814058'}
}
for fn, sites in checks.items():
    for pc, expected in sites.items():
        assert functions[fn]['instructions']['0x' + pc] == expected, (fn, pc)
assert 0x76a011 + 7 + 0x1fd44f8 == 0x273e510
assert 0x77d2f2 + 7 + 0x1fc1217 == 0x273e510
assert 0x643e72 + 2 + 42 == 0x643e9e

# Only a local fact: neither absence below nor a direct caller proves global
# unlocked execution; a transitive caller/helper may still hold G.
local = {}
for fn, info in functions.items():
    guard_sites = []
    for pc, ins in info['instructions'].items():
        m = re.search(r'RIP\+0x([0-9a-f]+)', ins)
        if m and (int(pc, 16) + 7 + int(m[1], 16)) & ((1 << 64) - 1) == 0x273e758:
            guard_sites.append(pc)
    lock_calls = re.findall(r'(?m)^[ \t]*bl _fn_0x1cf4(?:aa0|990)[ \t]*$', info['text'])
    local[fn] = dict(direct_G_rip_sites=guard_sites, direct_mutex_calls=len(lock_calls),
                     transitive_guard_or_retention_proven=False)
    assert not guard_sites and not lock_calls, fn

vt = list(struct.unpack('<2Q', base['elf_bytes'](0x2233268, 16)))
assert vt == [0x643e50, 0x643eb0]
with (root / 'out/wt-yield/out/lift/guest_image.bin').open('rb') as image:
    image.seek(0x2233268)
    assert image.read(16) == base['elf_bytes'](0x2233268, 16)

# Discovery index from historical source files; not a claim that every final
# selected unit in the application has been audited for external entry paths.
discovery = {'769fa0': [], '77d2d0': []}
pattern = re.compile(r'(?m)^[ \t]*(?:bl|b) _fn_0x(769fa0|77d2d0)[ \t]*$')
for path in sorted((root / 'out/t2354-f41/sources').glob('code_*.s')):
    text = path.read_text()
    headers = list(re.finditer(r'(?m)^\.globl (_fn_0x[0-9a-f]+)', text))
    offsets = [m.start() for m in headers]
    for match in pattern.finditer(text):
        h = headers[bisect.bisect_right(offsets, match.start()) - 1]
        pc = re.findall(r'// (0x[0-9a-f]+): ([^\n]+)', text[h.end():match.start()])[-1]
        discovery[match[1]].append(dict(unit=path.name, caller=h[1], pc=pc[0], instruction=pc[1]))
installers = {(r['caller'], r['pc']) for r in discovery['77d2d0']}
assert installers == {('_fn_0x76e0c0', '0x76e664'), ('_fn_0x7723a0', '0x77588a'), ('_fn_0xa2bf30', '0xa2c335')}
for info in functions.values(): del info['text']
result = dict(task='T3423', status='STATIC_ENTRY_BOUNDARIES_IDENTIFIED_EXCLUSION_NOT_PROVEN',
    selected_units=units, asserted_sites=sum(map(len, checks.values())), functions=functions,
    local_checks=local, historical_discovery_only=discovery, destructor_vtable=vt,
    frontiers={
      'retire': 'vtable 0x2233268 slot0 -> 643e50: object+12 bit0 set bypasses helper calls, tail769fa0 at643ea7. Caller-entry guard/retention contract remains unproven.',
      'install': 'entry contracts 76e0c0 ->76e664, 7723a0 ->77588a, a2bf30 ->a2c335; no local G acquisition, transitive calls/virtual hooks may impose unknown contracts.',
      'object_virtual_248': 'separate unresolved interface, not examined in this task'},
    limits=['No observed unlocked execution or physical race is claimed.',
            'No global dominance/retention proof follows from the historical caller index.',
            'T3420 guard relation is supplied context; this task does not reopen it.',
            'No runtime/corpus/NRO/barrier changes; N1.4 blocked.'])
out = root / 'out/t3423'
out.mkdir(parents=True, exist_ok=True)
(out / 'proof.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(status=result['status'], selected_units=len(units), asserted_sites=result['asserted_sites'],
                     historical_sites={fn: len(rows) for fn, rows in discovery.items()}, output=str(out / 'proof.json'))))
