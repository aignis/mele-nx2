"""Static alias/CFG proof for T3398; reads selected corpus, original ELF and flat image.
No compiler, emulator, guest execution or mutation of inputs.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--root', type=Path, required=True)
p.add_argument('--elf', type=Path, default=Path('C:/src/games/me1/eboot.bin'))
a = p.parse_args()
root = a.root.resolve()
out = root / 'out/t3398'
out.mkdir(parents=True, exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads((root/p).read_text(encoding='utf-8-sig'))

selection = read('out/t3264/link-selection.json')['selected']['switch']
units = {}
for chunk in ('135','151'):
    rel = 'out/t2354-f41/sources/code_'+chunk+'.s'
    data = (root/rel).read_bytes()
    receipt = read('out/t2354-f41/compile-receipts/code_'+chunk+'.json')
    assert sha(data) == receipt['sources'][0]['sha256_before']
    obj = 'out/t2354-f41/thor/code_'+chunk+'.o'
    assert sha((root/obj).read_bytes()) == selection['/mnt/v/masseffect/me1-sw2/'+obj]
    assert 'LOAD /mnt/v/masseffect/me1-sw2/'+obj in (root/'out/t2592-thor-01/thor.map').read_text()
    units[chunk] = {'source':rel,'source_sha256':sha(data),'object':obj,
                    'object_sha256':sha((root/obj).read_bytes()),'text':data.decode()}

functions = {}
for chunk, names in {'135':['6a2870','6a23d0','6a2a40','6a2b40'], '151':['791000']}.items():
    for fn in names:
        text = units[chunk]['text'].split('_fn_0x'+fn+':',1)[1].split('.globl',1)[0]
        ins = re.findall(r'// (0x[0-9a-f]+): ([^\n]+)',text)
        functions[fn] = {'instructions':dict(ins), 'text':text}

def site(fn, pc, expected):
    assert functions[fn]['instructions']['0x'+pc] == expected, (fn,pc)

# Explicit register/field assignments supporting alias equations in inventory.md.
checks = [
 ('791000','7911ac','MOV RBX, RAX'),
 ('791000','79120d','MOV [RBX+0x40], RAX'),
 ('791000','79121c','MOV [RBX+0x50], RAX'),
 ('791000','791224','MOV [RBX+0x60], RAX'),
 ('791000','79129a','MOV [RSP+Reg(0)+0x40], RBX'),
 ('791000','7912ed','MOV [RAX+0x18], RBX'),
 ('791000','7912f1','MOV [RSP+Reg(0)+0x38], RAX'),
 ('791000','791429','MOV [RSP+Reg(0)+0x50], RBX'),
 ('791000','79147c','MOV [RAX+0x18], RBX'),
 ('791000','791480','MOV [RSP+Reg(0)+0x48], RAX'),
 ('791000','7915b8','MOV [RSP+Reg(0)+0x60], RBX'),
 ('791000','79160b','MOV [RAX+0x18], RBX'),
 ('791000','79160f','MOV [RSP+Reg(0)+0x58], RAX'),
 ('791000','791747','MOV [RSP+Reg(0)+0x70], RBX'),
 ('791000','79179a','MOV [RAX+0x18], RBX'),
 ('791000','79179e','MOV [RSP+Reg(0)+0x68], RAX'),
 ('791000','792124','MOV RAX, [RSP+RCX+0x40]'),
 ('791000','792129','MOV RSI, [RAX+0x50]'),
 ('791000','79212d','MFENCE'),
 ('791000','792176','MOV R13, [RCX]'),
 ('791000','792183','ADD [RAX+0x60], RCX'),
 ('791000','792190','LOCK DEC [RAX+0x78]'),
 ('6a23d0','6a23f3','MOV RCX, [RDI+0x18]'),
 ('6a23d0','6a2400','MOV [RBP-0x48], RCX'),
 ('6a23d0','6a24a4','MOV RDI, [RBP-0x48]'),
 ('6a2870','6a288e','MOV R15, RDI'),
 ('6a2870','6a29b8','MOV RAX, [R15+0x60]'),
 ('6a2870','6a29cc','MOV [R14], RBX'),
 ('6a2870','6a29d1','MFENCE'),
 ('6a2870','6a29d4','MOV [R15+0x50], R12'),
]
for args in checks: site(*args)

def block_for(fn,pc):
    text=functions[fn]['text']
    m=re.search(r'(?m)^\s*// 0x'+pc+r':',text)
    end=text.find('\n    // ',m.end())
    return text[m.start():end if end>=0 else len(text)].strip()

# Reconstruct lifted local CFG from labels and actual AArch64 branch targets.
# No inferred edge to another function and no fabricated indirect-call target.
cfg={}
for fn in ('6a2870','6a23d0','791000'):
    text=functions[fn]['text']; parts=re.split(r'(?m)^(L_fn_0x[0-9a-f]+_loc_0x[0-9a-f]+):\s*$',text)
    graph={}
    for i in range(1,len(parts),2):
        label,body=parts[i:i+2]
        targets=re.findall(r'(?m)^\s*b(?:\.[a-z]+)? (L_fn_[^\s]+)',body)
        lines=[l.strip() for l in body.splitlines() if l.strip() and not l.strip().startswith('//')]
        if i+2<len(parts) and lines and not re.match(r'^(?:b |ret\b|br\b)',lines[-1]):targets.append(parts[i+2])
        graph[label]=sorted(set(targets))
    cfg[fn]=graph

elf=a.elf.read_bytes()
assert elf[:4]==b'\x7fELF' and elf[4:6]==b'\x02\x01'
phoff=struct.unpack_from('<Q',elf,32)[0]; phsize,phnum=struct.unpack_from('<HH',elf,54)
def elf_bytes(addr,n):
    for i in range(phnum):
        typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<II6Q',elf,phoff+i*phsize)
        # Orbis PT_SCE_RELRO is mapped data in this ELF, including these vtables.
        if typ in (1,0x61000010) and va<=addr and addr+n<=va+fs:return elf[off+addr-va:off+addr-va+n]
    raise AssertionError(hex(addr))
with (root/'out/wt-yield/out/lift/guest_image.bin').open('rb') as f:
    f.seek(0x2235288); flat=f.read(32)
assert flat==elf_bytes(0x2235288,32)
vtable=list(struct.unpack('<4Q',flat))
assert vtable==[0x6a2360,0x6a2370,0x6a23d0,0x6a2860]
assert 'bl _fn_0x6a2870' in functions['6a23d0']['text']
assert 'dmb ish' in block_for('6a2870','6a29d1')
assert 'dmb ish' in block_for('791000','79212d')
assert 'str x17' in block_for('791000','792183')
assert 'ldaddal' in block_for('791000','792190')

for u in units.values():del u['text']
for f in functions.values():del f['text']
result={'task':'T3398','status':'STATIC_PAIR_AND_ALIAS_PROVEN_NOT_RUNTIME_SAFETY_PASS',
        'elf':{'path':str(a.elf),'sha256':sha(elf),'vtable_guest_address':'0x2235288',
               'vtable_entries':[hex(x) for x in vtable],'flat_image_bytes_match':True},
        'selected_units':units,'asserted_sites':len(checks),'functions':functions,'cfg':cfg,
        'alias_equations':['S+0x40=B0; S+0x38=W0; W0+0x18=B0',
                           'S+0x50=B1; S+0x48=W1; W1+0x18=B1',
                           'S+0x60=B2; S+0x58=W2; W2+0x18=B2',
                           'S+0x70=B3; S+0x68=W3; W3+0x18=B3',
                           'Run(W0): saved_B=[W0+0x18]; producer.RDI=saved_B; producer.R15=B0',
                           'consumer(i=0): RAX=[S+0x40]=B0; other i use 16-byte stride'],
        'limits':['No runtime address trace or physical weak-order stress.',
                  'Object pointer payload lifetime is not proven by ring-slot reuse.',
                  'Worker pool scheduling/completion memory order not audited end-to-end.']}
(out/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'status':result['status'],'selected_units':len(units),
                  'asserted_sites':len(checks),'vtable':'0x2235288 -> Run 0x6a23d0',
                  'output':str(out/'proof.json')}))
