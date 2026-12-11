"""T3428: object.vtable+0x248, conditional targets and borrowed references.

CLI inherited from audit.py. ELF scanning is discovery, never a closed dynamic
type set. No execution, compilation, or mutation of corpus/runtime inputs.
"""
import collections
import json
import re
import runpy
import struct
from pathlib import Path

base = runpy.run_path(str(Path(__file__).with_name('audit.py')))
root, sha = base['root'], base['sha']
units, functions = dict(base['units']), {}
names = {'129': ['643e50', '63e130'], '135': ['6a23d0', '6a2870'],
         '140': ['6eaa80', '6e90b0'], '151': ['792bc0'],
         '162': ['843b30', '838d10']}
link_map = (root / 'out/t2592-thor-01/thor.map').read_text()
for chunk, fns in names.items():
    rel = f'out/t2354-f41/sources/code_{chunk}.s'
    obj = f'out/t2354-f41/thor/code_{chunk}.o'
    data = (root / rel).read_bytes()
    receipt = base['read'](f'out/t2354-f41/compile-receipts/code_{chunk}.json')
    assert sha(data) == receipt['sources'][0]['sha256_before']
    object_sha = sha((root / obj).read_bytes())
    assert object_sha == receipt['object']['sha256']
    assert object_sha == base['selection']['/mnt/v/masseffect/me1-sw2/' + obj]
    assert 'LOAD /mnt/v/masseffect/me1-sw2/' + obj in link_map
    units[chunk] = dict(source=rel, source_sha256=sha(data), object=obj, object_sha256=object_sha)
    for fn in fns:
        text = data.decode().split('_fn_0x' + fn + ':', 1)[1].split('.globl', 1)[0]
        functions[fn] = dict(instructions=dict(re.findall(r'// (0x[0-9a-f]+): ([^\n]+)', text)), text=text)

checks = {
 '6a23d0': {
  '6a23f3': 'MOV RCX, [RDI+0x18]',
  '6a23f7': 'Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP-0x40], X0',
  '6a23fc': 'LEA RAX, [RCX+0x10]', '6a2404': 'MOV [RBP-0x68], RAX',
  '6a243a': 'MOV RDX, [RBP-0x68]', '6a2442': 'MOV RDX, [RDX]',
  '6a2445': 'MOV RDI, [RDX+8*RCX]', '6a2473': 'MOV R14, [RDI+0x58]',
  '6a2477': 'TEST [R14+0x220], 0x4', '6a2483': 'JE .+107',
  '6a2485': 'MOV RAX, [RDI]', '6a2488': 'LEA RSI, [RBP-0x40]',
  '6a248c': 'MOV R12, RDI', '6a248f': 'CALL [RAX+0x248]',
  '6a2495': 'CMP [RBP-0x38], 0x0', '6a24a0': 'MOV RSI, [RBP-0x40]',
  '6a24aa': 'ADD RSI, R15', '6a24ad': 'CALL .+958',
  '6a24b9': 'ADD R15, 0x8', '6a24c0': 'JL .-34',
  '6a24c2': 'CMP [RBP-0x34], 0x0', '6a24cd': 'MOV [RBP-0x38], 0x0',
  '6a24d4': 'JNS .+26', '6a24d6': 'LEA RDI, [RBP-0x40]',
  '6a24da': 'MOV EDX, 0x8', '6a24df': 'XOR ESI, ESI',
  '6a24e1': 'MOV [RBP-0x34], 0x0', '6a24e8': 'CALL .-474397',
  '6a27dd': 'MOV [RBP-0x38], 0x0', '6a27e5': 'MOV RBX, [RBP-0x40]',
  '6a281b': 'MOV RSI, RBX', '6a2820': 'CALL [RAX+0x20]'},
 '643e50': {'643e56': 'LEA RAX, [RIP+0x1bef40b]', '643e67': 'MOV [RDI], RAX'},
 '63e130': {'63e130': 'RET'},
 '6eaa80': {'6eaa8a': 'LEA RAX, [RIP+0x1b4e287]', '6eaa94': 'MOV [RDI], RAX'},
 '843b30': {'843b37': 'LEA RAX, [RIP+0x1a0e4da]', '843b41': 'MOV [RDI], RAX'},
 '6e90b0': {'6e90e0': 'MOV [RBP-0x30], RSI',
  '6e9207': 'MOV RCX, [R12+Reg(0)+0x1c0]', '6e920f': 'MOV RDI, [RBP-0x30]',
  '6e9217': 'MOV RSI, [RCX+8*RAX+0x8]', '6e921c': 'CALL .+694687',
  '6e9360': 'MOV RAX, [R12+Reg(0)+0x210]', '6e936b': 'MOV RSI, [RAX+RBX]',
  '6e936f': 'CALL .+694348'},
 '838d10': {'838d1a': 'MOV RAX, [RDI+0xd0]', '838d2f': 'MOV R14, RSI',
  '838d40': 'MOV RAX, [RAX+0xb8]', '838d47': 'MOV RDI, R14',
  '838d4a': 'MOV RSI, [RAX+8*RBX]', '838d4e': 'CALL .-680339'},
 '792bc0': {'792bd1': 'MOV RBX, RSI', '792bd4': 'MOV R14, RDI',
  '792bf7': 'MOV RAX, [RBX+0x10]', '792bfb': 'BT RAX, 0x21',
  '792c0f': 'MOV [RBX+0x10], RAX', '792c13': 'MOVSXD R15, [R14+0x8]',
  '792c1b': 'MOV [R14+0x8], EDI', '792c1f': 'MOV ESI, [R14+0xc]',
  '792c28': 'MOV EDX, 0x8', '792c45': 'MOV RAX, [R14]',
  '792c48': 'MOV [RAX+8*R15], RBX'},
 '6a2870': {'6a287b': 'MOV RBX, [RSI]'}
}
for fn, sites in checks.items():
    for pc, expected in sites.items():
        assert functions[fn]['instructions']['0x' + pc] == expected, (fn, pc)
assert functions['63e130']['instructions'] == {'0x63e130': 'RET'}
for pc, delta in [(0x6e921c, 694687), (0x6e936f, 694348), (0x838d4e, -680339)]:
    assert pc + 5 + delta == 0x792bc0
assert 0x6a24ad + 5 + 958 == 0x6a2870
assert 0x6a24c0 + 2 - 34 == 0x6a24a0
assert 0x6a2483 + 2 + 107 == 0x6a24f0

tables = []
with (root / 'out/wt-yield/out/lift/guest_image.bin').open('rb') as image:
    for addr, target, pc, disp in [(0x2233268, 0x63e130, 0x643e56, 0x1bef40b),
                                  (0x2238d18, 0x6e90b0, 0x6eaa8a, 0x1b4e287),
                                  (0x2252018, 0x838d10, 0x843b37, 0x1a0e4da)]:
        assert pc + 7 + disp == addr
        data = base['elf_bytes'](addr, 0x250)
        image.seek(addr)
        assert image.read(len(data)) == data
        assert struct.unpack_from('<Q', data, 0x248)[0] == target
        tables.append(dict(vtable=hex(addr), slot='0x248', target=hex(target),
                           installed_at=hex(pc), elf_flat_match=True))

# Bounded discovery: zero/zero header, 74 consecutive executable-range pointers,
# and two shared function addresses. This is a byte-pattern index, not RTTI or
# a proof that these tables can reach this call site. Do not promote to type set.
catalog = []
elf = base['elf']
for i in range(base['phnum']):
    typ, flags, off, va, pa, fs, ms, align = struct.unpack_from('<II6Q', elf, base['phoff'] + i*base['phsize'])
    if typ != 0x61000010:
        continue
    q = struct.unpack('<' + str(fs // 8) + 'Q', elf[off:off+fs//8*8])
    for j in range(2, len(q)-73):
        if q[j-2:j] != (0, 0) or q[j+2:j+4] != (0x63db30, 0x63db40):
            continue
        if all(0x10000 <= x < 0x2104c4c for x in q[j:j+74]):
            catalog.append(dict(candidate_vtable=hex(va+j*8), slot248=hex(q[j+73])))

local = {}
for fn in ['6e90b0', '838d10', '792bc0']:
    t = functions[fn]['text']
    mutex = re.findall(r'(?m)^\s*bl _fn_0x1cf4(?:aa0|990)\s*$', t)
    assert not mutex
    local[fn] = dict(direct_G_sites=[], direct_mutex_calls=len(mutex),
                     transitive_exclusion_or_retention_proven=False)
    for pc, ins in functions[fn]['instructions'].items():
        m = re.search(r'RIP\+0x([0-9a-f]+)', ins)
        if m and (int(pc, 16)+7+int(m[1], 16)) & ((1<<64)-1) == 0x273e758:
            local[fn]['direct_G_sites'].append(pc)
    assert not local[fn]['direct_G_sites']
for info in functions.values():
    del info['text']
result = dict(task='T3428', status='STATIC_VIRTUAL_INTERFACE_BOUNDED_RETENTION_NOT_PROVEN',
    selected_units=units, asserted_sites=sum(map(len, checks.values())),
    functions=functions, conditional_table_targets=tables, local_checks=local,
    elf_pattern_discovery_only=catalog,
    discovery_target_counts=dict(collections.Counter(x['slot248'] for x in catalog)),
    contract=dict(receiver='O=B.list10[i]; seeds from global table and prior rounds, no closed vptr set',
                  output='RSI=&D; D={u64* data,i32 count,i32 capacity/flags}; stride8',
                  references='792bc0 appends raw pointer, clears bit33; no pointee retain shown',
                  lifetime='D storage reset/released separately; pointees passed to ring/later rounds',
                  frontier='Reachable vptr set under metadata+220 bit2 gate, external exclusion of source arrays and pointee reclamation throughout all later rounds'),
    limits=['Conditional dispatch targets, not observed reachability or an exhaustive dynamic set.',
            'No global exclusion follows from local absence of G/mutex operations.',
            'Bit33 marking is not a refcount; allocation helpers remain external contracts.',
            'No corpus/runtime/NRO changes, execution or N1.4 implementation.'])
out = root / 'out/t3428'
out.mkdir(parents=True, exist_ok=True)
(out / 'proof.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
print(json.dumps(dict(status=result['status'], selected_units=len(units),
    asserted_sites=result['asserted_sites'], conditional_targets=len(tables),
    discovery_candidates=len(catalog), discovery_targets=len(result['discovery_target_counts']),
    output=str(out / 'proof.json'))))
