#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,shutil,subprocess
r=Path(__file__).resolve().parents[1];o=r/'out/t67';dst=o/'library';dst.mkdir(parents=True,exist_ok=True)
e=Path('/home/icasula/e1-t703-global-gate/out/t703/delivery.json');d=json.loads(e.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert d['commit'].startswith('49012961') and d['base'].startswith('c88b60cb')
base=Path('/home/icasula/e2-t63-nro63-submit-gate/out/t63/library/libshadps4_videocore_sw2.a');lib=dst/base.name;shutil.copy2(base,lib)
for row in d['objects']:
 p=Path(row['path']);assert sha(p)==row['sha256'];assert sha(Path(row['source']))==row['source_sha256']
 assert sha(p.with_name(p.name+'.json'))==row['command_sha256'];dep=p.with_name(p.name+'.d');assert sha(dep)==row['depfile_sha256']
 text=dep.read_text();assert '/e2-integration-me1/out/nro54-library/tree' not in text
 shutil.copy2(p,dst/p.name);shutil.copy2(dep,dst/dep.name)
 subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(lib),str(dst/p.name)],check=True)
 member=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(lib),p.name]);assert hashlib.sha256(member).hexdigest()==row['sha256']
assert sha(Path(d['tests_log']))==d['tests_sha256']
(o/'reused-e1.json').write_text(json.dumps(d,indent=2))
(o/'library.json').write_text(json.dumps(dict(base=str(base),base_sha256=sha(base),path=str(lib),sha256=sha(lib),uniform_members=d['objects'],abi='T703 changes no headers or option indices; seven objects from one E1 tree'),indent=2))
print('PASS seven exact E1 archive members')
