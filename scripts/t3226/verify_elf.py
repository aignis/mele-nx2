"""Run after E2's next clean link: verify_elf.py ELF MAP [OUTPUT.json]."""
from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');elf=Path(sys.argv[1]);mapfile=Path(sys.argv[2]);out=Path(sys.argv[3])if len(sys.argv)>3 else R/'out/t3226-build/linked-check.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((R/'out/t3226-build/objects.json').read_text());obj=manifest['objects'][0];assert sha(obj['path'])==obj['sha256']
binary,sections,syms,ph=read(elf);assert 'lift_heap_lock_wait' in syms,'missing heap LOCK helper: stale heap object'
start,size=syms['lift_heap_lock_wait'][3:5];assert start and size
text=mapfile.read_text();assert str(obj['path'])in text,'new object path absent from map'
# Require executable helper attribution to the delivered object, not just a LOAD row.
match=re.search(r' \.text\.lift_heap_lock_wait\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+([^\n]+)',text);assert match and int(match[1],16)==start and match[3].strip()==obj['path']
dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--start-address='+hex(start),'--stop-address='+hex(start+size),str(elf)],text=True)
for target in ['mutexTryLock','mutexLock','lift_frame_wait_begin_detail','lift_frame_wait_end']:assert target in dis,('helper lost required call or symbol',target)
assert 'malloc>'not in dis and 'calloc>'not in dis and 'realloc>'not in dis
out.with_suffix('.asm').write_text(dis);r=dict(status='PASS_LINKED_GUEST_HEAP_LOCK_CALLS',elf_sha256=sha(elf),map_sha256=sha(mapfile),object=obj,helper_address=hex(start),helper_bytes=size,scope='Linked helper calls and executable map attribution; not physical timing or global lock coverage.');out.write_text(json.dumps(r,indent=2));print(r['status'])
