"""Export immutable guest import metadata and native shim symbols from the actual ELF."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();s=a.stage.resolve();root=Path(__file__).resolve().parents[1]
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=s/'hle-imports';d.mkdir(exist_ok=False)
elf=s/'candidate.elf';nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
raw=subprocess.check_output([nm,'-an',str(elf)]);(d/'elf-symbols.txt').write_bytes(raw)
symbols=[]
for line in raw.decode().splitlines():
 parts=line.split()
 if len(parts)==3 and parts[2].startswith('_shim_'):symbols.append({'elf_address':'0x'+parts[0],'kind':parts[1],'symbol':parts[2]})
assert symbols
origins={}
for rel in ['out/codex-imports/final/import_map.json','out/codex-imports/final/import_map.c','out/codex-imports/final/import_map.h','out/pd3-gen/imports_gen.c','out/pd3-gen/import_names.c','out/pd3-gen/import_ids.c','out/lift-gen/shims_gen.c']:
 src=root/rel;dst=d/Path(rel).name;shutil.copyfile(src,dst);origins[rel]=h(src)
 # Every compiled C/header input must equal the builder snapshot.
 if src.suffix in ('.c','.h'):assert h(src)==h(s/'sources'/rel)
(s/'hle-import-map.json').write_text(json.dumps({'build_id':(s/'build-id.txt').read_text().strip(),'elf_sha256':h(elf),'metadata':origins,'native_shims':symbols,'command':[nm,'-an',str(elf)],'identity_interpretation':'identity is the runtime shim pointer. ELF addresses need the runtime load bias; do not compare raw relocated pointers directly. Guest site is looked up separately in import_map metadata. Unresolved identities remain unknown. No runtime dereference from UI.'},indent=2))
print('HLE_IMPORT_MAP_PASS',len(symbols))
