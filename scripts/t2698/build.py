"""WSL: build.py COMMIT; frozen sources, known corrected recipes, compile receipts."""
from pathlib import Path
import subprocess,json,sys,tarfile,io,shutil,time,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2698');O.mkdir(exist_ok=True);R=O/'source';R.mkdir(exist_ok=True)
G=['git','-C','/mnt/v/masseffect/me1-sw2'];commit=subprocess.check_output(G+['rev-parse',sys.argv[1]],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,p)
recipe=json.loads((O.parent/'t2638/t2632-corrected-recipe.json').read_text());units=[]
for u in recipe['units']:
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2632/work/source',str(R)) for x in u['command']]
 obj=Path('/tmp/me1-build/t2698')/u['unit'];obj.parent.mkdir(parents=True,exist_ok=True)
 cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(obj)+'.d'
 assert Path(cmd[cmd.index('-c')+1]).is_relative_to(R)
 units.append(dict(unit=u['unit'],command=cmd))
(O/'recipe.json').write_text(json.dumps(dict(commit=commit,units=units),indent=2))
sys.path.insert(0,str(R/'scripts/t1987'))
import compile_with_receipt as wrapper
from functools import lru_cache
# Cache immutable Git blob identity across units; disk/source before-after hashing stays live.
wrapper._git_blob_info=lru_cache(maxsize=None)(wrapper._git_blob_info)
compile_with_receipt=wrapper.compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
results=[];start=time.monotonic()
for u in units:
 cmd=u['command'];name=u['unit']
 existing=O/(name+'.receipt.json')
 if existing.exists() and (O/name).exists():
  previous=json.loads(existing.read_text())
  if previous['compile_returncode']==0 and previous['sources'][0]['commit']==commit and previous['command']==cmd and sha(O/name)==previous['object']['sha256']:
   assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in previous['sources']+previous['headers'] if x['origin']=='git')
   results.append(dict(unit=name,sha256=sha(O/name)));print('verified reuse',name,flush=True);continue
 src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);dep=Path(cmd[cmd.index('-MF')+1])
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(obj)+'.deps'
 q=subprocess.run(probe,capture_output=True,text=True);assert q.returncode==0,q.stderr
 paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[]
 for value in paths:
  p=Path(value)
  if p.is_relative_to(R) and p!=src:
   gp=p.relative_to(R).as_posix().replace('header-overlay/','renderer/base133/base/');headers.append((gp,str(p)))
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo='/mnt/v/masseffect/me1-sw2',source_commit=commit,sources=[(src.relative_to(R).as_posix(),str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
 (O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-5000:]
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'] if x['origin']=='git')
 shutil.copy2(obj,O/name);results.append(dict(unit=name,sha256=sha(obj)));print('compiled',name,flush=True)
archive=O/'libvideocore-t2698.a';subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive)]+[str(O/x['unit']) for x in results],check=True)
for x in results:
 data=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),x['unit']]);assert hashlib.sha256(data).hexdigest()==x['sha256']
(O/'build.json').write_text(json.dumps(dict(commit=commit,seconds=time.monotonic()-start,objects=results,archive_sha256=sha(archive),coverage='Changed coherent consumers only; delta archive, not full renderer or NRO'),indent=2));print('ARCHIVE PASS',len(results),flush=True)
