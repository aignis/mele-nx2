"""Merge immutable E1 admission/exit sources with E3 recovery and rebuild E1 members."""
import argparse,json,shutil,subprocess,hashlib
from pathlib import Path
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
a=argparse.ArgumentParser();a.add_argument('--e1',type=Path,required=True);a.add_argument('--recovery',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--base-library',type=Path,required=True);x=a.parse_args();x.out.mkdir(parents=True,exist_ok=False)
src=x.out/'source';shutil.copytree(x.e1/'delta/source',src);shutil.copytree(x.recovery/'source',src,dirs_exist_ok=True)
r=json.loads((x.e1/'receipt.json').read_text());rows=[]
for row in r['objects']:
 c=row['command'].copy();name=Path(c[c.index('-c')+1]).name
 assert (src/name).exists(),name
 c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(src/name);c[c.index('-o')+1]=str(x.out/row['member']);c[c.index('-MF')+1]=str(x.out/row['member'])+'.d'
 with (x.out/(row['member']+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 assert '.gnu.lto_' not in subprocess.check_output([P+'readelf','-SW',str(x.out/row['member'])],text=True)
 rows.append(dict(member=row['member'],command=c,sha256=hashlib.sha256((x.out/row['member']).read_bytes()).hexdigest()))
lib=x.out/'libshadps4_videocore_sw2.a';base=x.base_library;assert hashlib.sha256(base.read_bytes()).hexdigest()==r['base_archive_sha256'];shutil.copy2(base,lib)
subprocess.run([P+'ar','rD',str(lib),*[str(x.out/v['member']) for v in rows]],check=True);subprocess.run([P+'ranlib','-D',str(lib)],check=True)
(x.out/'merged-receipt.json').write_text(json.dumps(dict(objects=rows,archive_sha256=hashlib.sha256(lib.read_bytes()).hexdigest()),indent=2));print('PASS merged E1/E3 native library')
