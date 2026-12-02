"""Read-only initializer audit: objcopy always receives a separate output file."""
from pathlib import Path
import hashlib,json,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/renderer-lab/t1756';W=Path('/tmp/me1-build/t1756');tools='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
for i,r in enumerate(json.loads((O/'objects.json').read_text())['objects']):
 codes=[];relocations=[];entries=[]
 for n,p in enumerate([R/'out/night-20261201/renderer-lab/baseline/objects'/r['member'],R/r['object']]):
  before=sha(p);symbols=subprocess.check_output([tools+'nm','--defined-only',str(p)],text=True)
  names=[x.split()[-1] for x in symbols.splitlines() if '_GLOBAL__sub_I' in x];assert len(names)==1
  section='.text.startup.'+names[0];dump=W/f'init-safe-{i}-{n}.bin';scratch=W/f'inspect-copy-{i}-{n}.o'
  subprocess.run([tools+'objcopy','--dump-section',section+'='+str(dump),str(p),str(scratch)],check=True)
  assert sha(p)==before
  codes.append(dump.read_bytes());entries.append(names)
  rel=subprocess.check_output([tools+'objdump','-r','-j',section,str(p)],text=True)
  relocations.append([line.split() for line in rel.splitlines() if line.strip() and line.split()[0][0].isdigit() and 'R_AARCH64_' in line])
 assert codes[0]==codes[1] and relocations[0]==relocations[1],r['member']
 rows.append(dict(member=r['member'],initializer_machine_code_identical=True,initializer_relocations_identical=True,initializer_entry_count_unchanged=True,initializer_bytes=len(codes[0]),before_names=entries[0],after_names=entries[1],input_hashes_unchanged=True))
(O/'initializer-audit.json').write_text(json.dumps(rows,indent=2));print('PASS read-only initializer bytes and relocation targets',len(rows))
