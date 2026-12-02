"""Persist fault attribution and header-dependent rebuild closure; never rebuild E2."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t2127-replay-abi'
U = Path('/home/icasula/e3-t5-f952-20261123')
S = Path('/tmp/me1-build/t2099/source/renderer/base133')
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
fault = json.loads((O/'fault.json').read_text())
line = next(l for l in (O/'maps.txt').read_text().splitlines() if '/tmp/me1-build/t2115/replay' in l)
base = int(line.split('-')[0],16)-int(line.split()[2],16)
pc = int(fault['registers']['rip'],16)-base
symbol = subprocess.check_output(['llvm-symbolizer-19','--obj=/tmp/me1-build/t2115/replay',hex(pc)],text=True)
asm = subprocess.check_output(['objdump','-d','-C','/tmp/me1-build/t2115/replay'],text=True)
lines = asm.splitlines()
snippets = []
for i,l in enumerate(lines):
    if '0x1da18(' in l or ('call' in l and '<VideoCore::TextureCache::FindImage(' in l):
        snippets.extend(lines[max(0,i-5):i+3])
(O/'callers.asm').write_text('\n'.join(snippets))
(O/'fault.asm').write_text(subprocess.check_output(['objdump','-d','-C','--start-address='+str(pc-70),'--stop-address='+str(pc+70),'/tmp/me1-build/t2115/replay'],text=True))
changed = {}
for p in (S/'base').rglob('*.h'):
    n = p.relative_to(S/'base').as_posix()
    old = U/'upstream/src'/n
    if old.exists() and sha(old) != sha(p):
        changed[str(old)] = dict(header=n, inherited_sha256=sha(old), replacement_sha256=sha(p))
deps = subprocess.check_output(['ninja','-t','deps'],cwd=U/'build',text=True)
closure = []
link = json.loads((R/'out/t2115-linux/replay.json').read_text())[1]['command']
selected = set(link)
for block in deps.split('\n\n'):
    rows = block.splitlines()
    if not rows:
        continue
    obj = rows[0].split(': #deps')[0]
    hits = sorted({changed[l.strip()]['header'] for l in rows[1:] if l.strip() in changed})
    if hits and obj in selected:
        closure.append(dict(object=obj, changed_headers=hits))
assert pc == 0x3245410 and fault['instruction_bytes'].startswith('488b04c8')
assert fault['registers']['rax'] == '0x0' and fault['registers']['rcx'] == '0x1'
assert any('0x1da18(' in l for l in lines)
ctor = next(i for i,l in enumerate(lines) if '<Vulkan::Rasterizer::Rasterizer(' in l and l.endswith('>:'))
constructor = '\n'.join(lines[ctor:ctor+100])
assert '0x810(' in constructor
(O/'constructor.asm').write_text(constructor)
assert closure
result = dict(task='T2127', status='BANK_ABI_MISMATCH_REBUILD_REQUIRED',
    production_fault_established=False, pc_relative=hex(pc), symbol=symbol.strip(),
    instruction='mov (%rax,%rcx,8),%rax', null_object='TextureCache::page_table root pointer',
    accessed_address='0x8', texture_cache_this=fault['registers']['rdx'],
    cause='New backend inlines Rasterizer::GetTextureCache at +121368; inherited Rasterizer constructor puts TextureCache at +2064. FindImage reads its root at +11080 from a pointer displaced +119304. Recompile coherent consumers before production attribution.',
    offsets=dict(inherited_texture_cache=2064, replacement_texture_cache=121368, inherited_root=11080, replacement_root=11104),
    changed_headers=list(changed.values()), rebuild_inherited_selected=closure,
    rebuilt_already=['/tmp/me1-build/t2106/backend.o','/tmp/me1-build/t2106/liverpool.o'],
    action='Recompile listed inherited objects with one consistent base133 overlay/header/macro contract; relink backend/Liverpool against it. Include DirtyScanner and overlay support objects. No mappings rerun or production edits in T2127.',
    artifacts={str(p.relative_to(R)):sha(p) for p in (R/'out/t2115-linux/replay.log',R/'out/t2115-linux/replay.map',Path('/tmp/me1-build/t2115/replay'),O/'fault.json',O/'maps.txt') if p.is_relative_to(R)})
result['replay_binary_sha256']=sha('/tmp/me1-build/t2115/replay')
result['source_base']='e9c63cc7a27ac119c0219556a7d701200072c8a7'
result['closure_definition']='All selected inherited link inputs whose recorded Ninja dependencies contain one of the 23 differing overlay headers; conservative transitive header closure, not a proof of minimum semantic rebuild set.'
metadata = Path(__file__).resolve().parents[2]/'metadata/tasks/T2127'
metadata.mkdir(parents=True, exist_ok=True)
for mode in ('inherited','replacement'):
    layout = (O/(mode+'-layouts.txt')).read_text()
    short = '\n'.join(l for l in layout.splitlines() if len(l.split('|')[-1])-len(l.split('|')[-1].lstrip())<5 or '[sizeof=' in l)
    (metadata/(mode+'-layouts.txt')).write_text(short)
for name in ('fault.json','fault.asm','constructor.asm','callers.asm'):
    (metadata/name).write_text('\n'.join(l.rstrip() for l in (O/name).read_text().splitlines())+'\n')
(metadata/'result.json').write_text(json.dumps(result,indent=2))
(O/'result.json').write_text(json.dumps(result,indent=2))
print(dict(pc=hex(pc), changed_headers=len(changed), inherited_objects_to_rebuild=len(closure)))
