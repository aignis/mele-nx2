import hashlib,json,shutil,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from overlay import generate
ROOT=Path(__file__).resolve().parents[2];OUT=Path(sys.argv[1]).resolve();OUT.mkdir(parents=True,exist_ok=False)
BASE=Path('/home/icasula/e3-t1141/out/candidate');LIB='libshadps4_videocore_sw2.a';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(BASE/LIB)=='32e02a5591455f5d0cec3d8425ab0f44d760f68a3b53507627bea2159f6753c0'
assert sha(BASE/'tree/video_core/renderer_vulkan/vk_rasterizer.cpp')=='6b9bb85783a2185b662fc03081a2864cc18425f0c57fa349b961a2f39127f75b'
TREE=OUT/'tree';shutil.copytree(BASE/'tree',TREE,symlinks=True);generate(TREE)
changed={str(p.relative_to(TREE)):sha(p) for p in TREE.rglob('*') if p.is_file() and (not (BASE/'tree'/p.relative_to(TREE)).exists() or sha(p)!=sha(BASE/'tree'/p.relative_to(TREE)))}
files=['buffer_cache/buffer_cache','renderer_vulkan/vk_rasterizer','renderer_vulkan/vk_pipeline_cache','renderer_vulkan/vk_pipeline_serialization','renderer_vulkan/vk_compute_pipeline','renderer_vulkan/vk_scheduler','renderer_vulkan/vk_pipeline_common']
names=['src__video_core__'+n.replace('/','__')+'.cpp.o' for n in files]
for name in names:
 candidates=[BASE/(name+'.json'),Path('/home/icasula/e1-t1024-instrumentation/out/t1024')/(name+'.json'),Path('/home/icasula/e3-t1140/out/candidate')/(name+'.json')]
 recipe=next((p for p in candidates if p.exists()),None)
 if recipe is None:
  candidates=list(Path('/home/icasula/e2-t1062-nro89/out').rglob(name+'.json'));recipe=candidates[0] if candidates else None
 assert recipe,name
 cmd=json.loads(recipe.read_text());oldtree=str(recipe.parent/'tree')
 cmd=[c.replace(oldtree,str(TREE)) for c in cmd]
 # All source-tree include paths must point to the candidate, including inherited recipes.
 for i,c in enumerate(cmd):
  if '/tree/' in c or c.endswith('/tree'):
   prefix='-I' if c.startswith('-I') else ''; path=c[len(prefix):]; before=path.split('/tree')[0];cmd[i]=prefix+path.replace(before+'/tree',str(TREE))
 cmd[cmd.index('-o')+1]=str(OUT/name);cmd[cmd.index('-MF')+1]=str(OUT/(name+'.d'))
 (OUT/(name+'.json')).write_text(json.dumps(cmd))
 with (OUT/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
shutil.copyfile(BASE/LIB,OUT/LIB);subprocess.run([AR,'rs',OUT/LIB,*[OUT/n for n in names]],check=True)
with TemporaryDirectory(dir=OUT) as a, TemporaryDirectory(dir=OUT) as b:
 subprocess.run([AR,'x',BASE/LIB],cwd=a,check=True);subprocess.run([AR,'x',OUT/LIB],cwd=b,check=True)
 old={p.name:sha(p) for p in Path(a).iterdir()};new={p.name:sha(p) for p in Path(b).iterdir()}
 assert old.keys()==new.keys();assert {n for n in old if old[n]!=new[n]}==set(names)
receipt=dict(task='T1172 (captura acotada del dispatch)',base_library_sha256=sha(BASE/LIB),library_sha256=sha(OUT/LIB),source_commit=subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD'],text=True).strip(),changed_sources=changed,rebuilt=names,members=new,physical_validation=False,slm_modified=False)
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS',receipt['library_sha256'],len(new),'members')
