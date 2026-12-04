"""T3409: bounded static lifetime proof extending the T3398 alias audit.

Same CLI as audit.py. Inputs are read-only; evidence goes to out/t3409.
No assertion of physical memory safety or global payload ownership.
"""
import json
import re
import runpy
from pathlib import Path

base = runpy.run_path(str(Path(__file__).with_name('audit.py')))
root, sha = base['root'], base['sha']
units, functions = base['units'], base['functions']
selection = base['selection']
for chunk in ('152',):
    rel = f'out/t2354-f41/sources/code_{chunk}.s'
    data = (root / rel).read_bytes()
    receipt = base['read'](f'out/t2354-f41/compile-receipts/code_{chunk}.json')
    assert sha(data) == receipt['sources'][0]['sha256_before']
    obj = f'out/t2354-f41/thor/code_{chunk}.o'
    assert sha((root / obj).read_bytes()) == selection['/mnt/v/masseffect/me1-sw2/' + obj]
    assert 'LOAD /mnt/v/masseffect/me1-sw2/' + obj in (root / 'out/t2592-thor-01/thor.map').read_text()
    units[chunk] = dict(source=rel, source_sha256=sha(data), object=obj,
                        object_sha256=sha((root / obj).read_bytes()))
texts = {}
for chunk, names in {'135': ['6a2370', '6a2da0'], '152': ['7af940']}.items():
    source = (root / units[chunk]['source']).read_text()
    for fn in names:
        text = source.split('_fn_0x' + fn + ':', 1)[1].split('.globl', 1)[0]
        texts[fn] = text
        functions[fn] = {'instructions': dict(re.findall(r'// (0x[0-9a-f]+): ([^\n]+)', text))}

checks = {
 '791000': {
  '79118d': 'MOV ESI, 0x80', '791199': 'CALL [RAX+0x8]',
  '7911f7': 'MOV ESI, 0x1000', '791203': 'CALL [RAX+0x8]',
  '79120d': 'MOV [RBX+0x40], RAX', '791211': 'MOV [RBX+0x48], RCX',
  '791847': 'MOV [R12+Reg(0)+0x28], RDX',
  '792294': 'CMP [RAX+0x8], 0x0', '792298': 'JE .-406',
  '7922ee': 'MOV R15, [RDX]', '7922f8': 'ADD [RAX+0x60], RCX',
  '792305': 'LOCK DEC [RAX+0x78]', '792310': 'MOV EAX, [R15+0x8]',
  '79238a': 'MOV [RAX+8*RBX], R15', '792410': 'CALL [RAX+0x8]',
  '792413': 'JMP .-792', '792100': 'MOV [R12+Reg(0)], 0x0',
  '7920e3': 'CMP R14L, 0x4', '7920e7': 'JE .+1131',
  '792440': 'CMP RAX, 0x1', '792444': 'ADC R14L, 0x0',
  '792450': 'JE .-888', '792456': 'CMP [RBX+0x8], 0x0',
  '7924a2': 'MOV R13, [RSP+R12+0x80]', '7924c7': 'MOV [RAX+0x18], R13',
  '792501': 'MOV RSI, [RBX]', '79250b': 'ADD RDI, [R13+0x10]',
  '792513': 'CALL .+22430184', '79251b': 'ADD [R13+0x18], EAX',
  '792523': 'MOV [RBX+0x8], 0x0', '79254e': 'CALL .+119789',
  '7926f7': 'CALL [RAX+0x8]', '792729': 'CALL [RAX+0x8]',
  '79275b': 'CALL [RAX+0x8]', '79278d': 'CALL [RAX+0x8]'},
 '6a2870': {'6a287b': 'MOV RBX, [RSI]', '6a28b7': 'MOV [RSI], 0x0',
  '6a28f9': 'MOV [RBX+0x10], RCX', '6a294e': 'LOCK INC [R15+0x78]',
  '6a2980': 'MOV RAX, [R15+0x60]', '6a29b8': 'MOV RAX, [R15+0x60]'},
 '6a2a40': {'6a2a54': 'MOV R14, [RDI+0x40]', '6a2a8a': 'MOV RSI, R14',
  '6a2a8f': 'CALL [RAX+0x20]', '6a2a9a': 'MOV R14, [RBX+0x20]',
  '6a2ad5': 'CALL [RAX+0x20]', '6a2ae8': 'MOV R14, [RBX+0x10]',
  '6a2b23': 'CALL [RAX+0x20]'},
 '6a2b40': {'6a2b8f': 'CALL [RAX+0x20]', '6a2c53': 'MOV RSI, RBX',
  '6a2c58': 'MOV RAX, [RAX+0x20]', '6a2c60': 'JMP RAX'},
 '6a2370': {'6a23b0': 'MOV RSI, RBX', '6a23b5': 'MOV RAX, [RAX+0x20]',
  '6a23bf': 'JMP RAX'},
 '6a2da0': {'6a2e30': 'MOV RCX, [RIP+0x209b6d9]',
  '6a2e40': 'MOV RBX, [RCX+8*R14]', '6a2e8e': 'MOV R15, [R15+0x28]',
  '6a2ecc': 'MOV [RAX+8*R13], RBX'},
 '7af940': {'7af952': 'MOV R14, RSI', '7af9bd': 'MOV RAX, [R12+Reg(0)]',
  '7af9c4': 'MOV RSI, R14', '7af9c7': 'CALL [RAX+0x20]',
  '7afa29': 'MOV [RAX+8*R13], R14'}
}
for fn, sites in checks.items():
    for pc, expected in sites.items():
        assert functions[fn]['instructions']['0x' + pc] == expected, (fn, pc)

# B's actual deleting destructor, not an assumed name from a neighboring type.
import struct
vtable = list(struct.unpack('<4Q', base['elf_bytes'](0x22352c0, 32)))
assert vtable == [0x6a2a40, 0x6a2b40, 0, 0]
seed_vtable = list(struct.unpack('<4Q', base['elf_bytes'](0x22352e0, 32)))
assert seed_vtable == [0x6a2c70, 0x6a2cf0, 0x6a2da0, 0x6a2860]
with (root / 'out/wt-yield/out/lift/guest_image.bin').open('rb') as image:
    for addr in (0x22352c0, 0x22352e0):
        image.seek(addr)
        assert image.read(32) == base['elf_bytes'](addr, 32)

# Preserve real branch targets at the completion/drain gate.
graph = base['cfg']['791000']
def reachable(start, end):
    seen, todo = set(), [start]
    while todo:
        node = todo.pop()
        if node == end: return True
        if node in seen: continue
        seen.add(node)
        todo.extend(graph.get(node, []))
    return False
def label(pc): return 'L_fn_0x791000_loc_0x' + pc
assert label('792290') in graph
assert reachable(label('792290'), label('792100'))
# Check exact instruction destinations independently of emitted label grouping.
assert 0x792298 + 6 - 406 == 0x792108
assert 0x792413 + 5 - 792 == 0x792100
assert 0x792450 + 6 - 888 == 0x7920de

result = dict(task='T3409', status='STATIC_LIFETIME_BOUNDARIES_IDENTIFIED_NOT_SAFETY_PASS',
    selected_units=units, asserted_sites=sum(map(len, checks.values())),
    elf=base['result']['elf'], b_vtable=vtable, seed_vtable=seed_vtable,
    functions=functions, checked_sites=checks,
    root_reference_array_global=hex(0x6a2e30 + 7 + 0x209b6d9),
    slot_reuse_event='consumer copies u64 out of slot then publishes B+0x60; producer observes it before overwrite',
    backing_free_event='parent observes completion W+8, drains remaining slots, deletes W; after no W/pending lists deletes B through vtable+8',
    payload_reuse_event='not established: neither ring cursor nor B+0x78 nor array deallocation authorizes destroying the pointee',
    precise_boundaries=[
      'Pool 7af940: queued W is R14; indirect worker callback 7af9c7 receives it in RSI; callback concrete type and final W+8 store not established here.',
      'Seed objects originate in global array 0x273e510; child references originate at *RSI or virtual collector 6a248f; allocator/free exclusion contract not present in this slice.',
      'Allocator vtable+0x20 call identifies handoff of backing to allocator, not its later internal reuse.'],
    barriers_proposed_not_implemented={
      'forward': 'existing payload STR -> DMB -> B+50 STR; B+50 LDR -> DMB -> payload LDR',
      'return': 'release B+60 advance/wrap after slot load; acquire both producer B+60 probes before overwrite',
      'job_lifetime': 'publish initialized W/B through synchronized pool; release final completion after last W/B access; acquire completion before final drain/deletion; concrete callback unresolved',
      'pointee_lifetime': 'requires manager ownership/exclusion or retain/release contract; cursor barriers cannot create this contract'})
out = root / 'out/t3409'
out.mkdir(parents=True, exist_ok=True)
(out / 'proof.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(status=result['status'], selected_units=len(units),
                     asserted_sites=result['asserted_sites'], output=str(out / 'proof.json'))))
