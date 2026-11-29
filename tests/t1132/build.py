"""Recompose the two diagnostic members over the exact reviewed 93 input library."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True,exist_ok=False)
OLD = Path('/home/icasula/e3-t1125/out/candidate')
SEALED = Path('/home/icasula/e2-t1062-nro89/out/t1059/tree')
DELIVERY = Path('/mnt/v/masseffect/me1-sw2/out/t1129')
LIB = 'libshadps4_videocore_sw2.a'
AR = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
baseline = json.loads((DELIVERY/'input-receipt.json').read_text())
assert baseline == json.loads((OLD/'receipt.json').read_text())
assert baseline['source_commit'].startswith('31b1be85') and sha(OLD/LIB)==baseline['library_sha256']
assert shutil.disk_usage('/mnt/c').free > 20 * 1024**3
subprocess.run([sys.executable,ROOT/'tests/t1132/test.py'],check=True)
sys.path.insert(0,str(ROOT/'scripts'))
from t1076_overlay import generate
tree=OUT/'tree'
shutil.copytree(SEALED,tree,symlinks=True)
generate(tree,ROOT)
changed=[]
for path in tree.rglob('*'):
    if not path.is_file():
        continue
    rel=path.relative_to(tree)
    old=OLD/'tree'/rel
    if not old.exists() or sha(path)!=sha(old):
        changed.append(str(rel))
assert set(changed)=={'t1132_persist.h','t8_oom_diag.cpp','video_core/renderer_vulkan/vk_rasterizer.cpp'},changed
for rel,digest in baseline['new_files'].items():
    assert sha(OLD/'tree'/rel)==digest
affected=['src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o']
for name in affected:
    cmd=[word.replace(str(OLD/'tree'),str(tree)) for word in json.loads((OLD/(name+'.json')).read_text())]
    cmd[cmd.index('-o')+1]=str(OUT/name)
    cmd[cmd.index('-MF')+1]=str(OUT/(name+'.d'))
    (OUT/(name+'.json')).write_text(json.dumps(cmd))
    with (OUT/(name+'.log')).open('w') as log:
        subprocess.run(cmd,stdout=log,stderr=log,check=True)
shutil.copyfile(OLD/LIB,OUT/LIB)
subprocess.run([AR,'rs',OUT/LIB,*[OUT/n for n in affected]],check=True)
with TemporaryDirectory(dir=OUT) as tmp:
    subprocess.run([AR,'x',OUT/LIB],cwd=tmp,check=True)
    members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert members.keys()==baseline['members'].keys()
assert {n for n in members if members[n]!=baseline['members'][n]}==set(affected)
receipt=dict(task='T1132',source_commit=subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD'],text=True).strip(),
             base_commit='c0839d99', base_input=baseline['source_commit'],base_library_sha256=baseline['library_sha256'],
             library_sha256=sha(OUT/LIB),rebuilt=affected,members=members,new_files={n:sha(tree/n) for n in changed})
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS',receipt['source_commit'],receipt['library_sha256'],len(members),'members, two changed')
