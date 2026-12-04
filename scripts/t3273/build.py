"""Compile complete Switch backend from frozen delivery sources (no link)."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,shutil,sys
R=Path('/mnt/v/masseffect/me1-sw2');G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','entrega/3273-present-publication'],text=True).strip();B=Path('/tmp/me1-build/t3273-switch');S=B/'source';S.mkdir(parents=True,exist_ok=True);O=R/'out/t3273/build';O.mkdir(exist_ok=True,parents=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'renderer/base133','runtime/switch/source','scripts/t1987'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
recipe=json.loads(subprocess.check_output(G+['show',c+':metadata/tasks/T2538/recipe.json']))
cmd=[v.replace('/tmp/me1-build/t2538',str(B))for v in recipe['units'][0]['command']]
for f,v in [('-c',str(S/'renderer/base133/layers/01/backend.cpp')),('-o',str(B/'backend.o')),('-MF',str(B/'backend.d'))]:cmd[cmd.index(f)+1]=v
for inc in [S/'runtime/switch/source',S/'renderer/base133/layers/00',S/'renderer/base133/layers/07',Path('/home/icasula/e3-t5-f952-20261123/upstream/src')]:cmd.insert(cmd.index('-c'),'-I'+str(inc))
(O/'command.json').write_text(json.dumps(dict(commit=c,command=cmd),indent=2))
# Generated receipt binds actual compiled input dependencies, rather than a
# manually filled list. Overlay headers retain their base Git path.
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
paths=(B/'backend.d').read_text().replace('\\\n',' ').split(':',1)[1].split()
headers=[]
for path in paths:
 q=Path(path)
 if q.is_file() and q.is_relative_to(S) and q!=S/'renderer/base133/layers/01/backend.cpp':headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(B/'backend.o'),object_name='backend.cpp.o',receipt_path=str(O/'backend.receipt.json'),command=cmd,source_repo=str(R),source_commit=c,sources=[('renderer/base133/layers/01/backend.cpp',str(S/'renderer/base133/layers/01/backend.cpp'))],headers=headers,depfile=str(B/'backend.d'),depfile_repo_root=str(S))
(O/'compile.log').write_text(stdout+stderr);assert rc==0,stderr[-5000:]
assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
shutil.copyfile(B/'backend.o',O/'backend.o')
archive=O/'libt3273-changed.a';subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),str(O/'backend.o')],check=True)
(O/'objects.json').write_text(json.dumps(dict(commit=c,backend_sha256=hashlib.sha256((O/'backend.o').read_bytes()).hexdigest(),archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),scope='Changed backend object only; NOT a drop-in full renderer archive. All inline Snapshots consumers need rebuilding before an NRO.'),indent=2));print('PASS complete Switch backend, generated receipt, changed-object archive')
