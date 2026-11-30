"""T1513 (medida Normandy): regenerate after final link only."""
from pathlib import Path
import argparse,json,re,subprocess,hashlib
from import_dictionary import dictionary
p=argparse.ArgumentParser();p.add_argument('--elf',type=Path,required=True);p.add_argument('--nro',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
d=dictionary(a.elf)
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',str(a.elf)],text=True)
d['guest_functions']=[dict(guest=hex(int(m[1],16)),name=z[2],host=z[0]) for line in nm.splitlines() if len(z:=line.split())==3 and (m:=re.fullmatch(r'_fn_0x([0-9a-f]+)',z[2]))]
assert len(d['guest_functions'])==75320
ref=json.loads((Path(__file__).parent/'dictionary126.json').read_text())
assert {x['guest'] for x in d['guest_functions']}=={x['guest'] for x in ref['guest_functions']}
d['nro_sha256']=hashlib.sha256(a.nro.read_bytes()).hexdigest()
d['corpus_objects']=ref['corpus_objects'];d['host_addresses']='ELF virtual addresses; apply runtime relocation base separately'
a.output.write_text(json.dumps(d,indent=2)+'\n');print('PASS dictionary',len(d['guest_functions']),'guest functions')
