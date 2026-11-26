from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];E=Path(__file__).parent/'evidence';O=R/'out/t272';base=Path('/home/icasula/e2-t261-nro26');m=json.loads((base/'dist/26-ME1-19-adaptive-retry-shared.delivery.json').read_text());linked=base/'runtime/switch/26-ME1-19-adaptive-retry-shared.elf';patched=Path(m['elf']['path']);tmp=O/'recreated26.elf';O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=subprocess.run(['python3',str(base/'scripts/patch_replay_libgcc.py'),str(linked),str(tmp)],capture_output=True,text=True,check=True)
assert sha(tmp)==sha(patched)==m['elf']['sha256'];assert sha(Path(m['nro']['path']))==m['nro']['sha256']
changed=[]
with linked.open('rb') as a,patched.open('rb') as b:
 offset=0
 while True:
  x=a.read(65536);y=b.read(65536)
  if not x:break
  if x!=y:changed += [offset+i for i,(u,v) in enumerate(zip(x,y)) if u!=v]
  offset+=len(x)
assert len(changed)==15
(E/'base26-identity.json').write_text(json.dumps(dict(linked_elf=str(linked),linked_sha256=sha(linked),nro_input_elf=str(patched),nro_input_sha256=sha(patched),recreated_sha256=sha(tmp),patch_output=p.stdout+p.stderr,changed_byte_offsets=changed,nro=m['nro'],explanation='T270 cited linked pre-libgcc ELF; T261 delivery manifest cites patched nx2 ELF actually passed to elf2nro. Same layout; five guarded libgcc instructions patched.'),indent=2))
print('PASS exact26 linker->patch->NRO identity')
