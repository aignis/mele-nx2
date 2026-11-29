"""Recompose the diagnostic members over the exact blocked 95 input library."""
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
OLD = Path('/home/icasula/e3-t1140/out/candidate')
SEALED = Path('/home/icasula/e2-t1062-nro89/out/t1059/tree')
DELIVERY = Path('/mnt/v/masseffect/me1-sw2/out/t1141')
LIB = 'libshadps4_videocore_sw2.a'
AR = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
baseline = json.loads((DELIVERY/'input-receipt.json').read_text())
assert baseline == json.loads((OLD/'receipt.json').read_text())
assert baseline['source_commit'].startswith('19f972c8') and sha(OLD/LIB)==baseline['library_sha256']
assert shutil.disk_usage('/mnt/c').free > 20 * 1024**3
subprocess.run([sys.executable,ROOT/'tests/t1141/test.py'],check=True)
sys.path.insert(0,str(ROOT/'scripts'))
from t1076_overlay import generate
tree=OUT/'tree'
shutil.copytree(SEALED,tree,symlinks=True)
generate(tree,ROOT)
direct=(tree/'video_core/renderer_vulkan/vk_rasterizer.cpp').read_text().split('void Rasterizer::DispatchDirect()',1)[1].split('void Rasterizer::DispatchIndirect',1)[0]
steps=['if (isolate) drain(T1141::Previous)', 'if (!BindResources(pipeline))',
       'pipelineBarrier2(deps)', 'drain(T1141::Preparation)', 'pipeline->BindResources(',
       'const auto cmdbuf = scheduler.CommandBuffer()', 'cmdbuf.bindPipeline(', 'cmdbuf.dispatch(',
       'if (isolate) drain(T1141::Dispatch)']
assert all(direct.count(s)==1 for s in steps)
assert [direct.index(s) for s in steps] == sorted(direct.index(s) for s in steps)
assert 'mark_dispatch(4)' not in direct
changed=[]
for path in tree.rglob('*'):
    if not path.is_file():
        continue
    rel=path.relative_to(tree)
    old=OLD/'tree'/rel
    if not old.exists() or sha(path)!=sha(old):
        changed.append(str(rel))
assert set(changed)=={'t1141_wait.h','video_core/renderer_vulkan/vk_master_semaphore.cpp','t8_oom_diag.cpp','video_core/renderer_vulkan/vk_rasterizer.cpp'},changed
for rel,digest in baseline['new_files'].items():
    assert sha(OLD/'tree'/rel)==digest
affected=['src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o']
affected.append('src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o')
recipes = Path('/home/icasula/e1-t1024-instrumentation/out/t1024')
for name in affected:
    base=OLD if (OLD/(name+'.json')).is_file() else recipes
    cmd=[word.replace(str(base/'tree'),str(tree)) for word in json.loads((base/(name+'.json')).read_text())]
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
receipt=dict(task='T1141',source_commit=subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD'],text=True).strip(),
             base_commit='9395f6a8', base_input=baseline['source_commit'],base_library_sha256=baseline['library_sha256'],
             library_sha256=sha(OUT/LIB),rebuilt=affected,members=members,new_files={n:sha(tree/n) for n in changed})
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS',receipt['source_commit'],receipt['library_sha256'],len(members),'members, three changed')
