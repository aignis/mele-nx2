"""T2636: repeat the eleven T2611 compile recipes using exact F4 renderer bytes.
Run in WSL: python3 prepare.py; python3 build.py; python3 compare.py.
Never writes to inherited inputs, never links.
"""
from pathlib import Path
import subprocess,json,tarfile,io,hashlib,shutil,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2636');W=O/'work';R=W/'source';G=['git','-C','/mnt/v/masseffect/me1-sw2'];commit=subprocess.check_output(G+['rev-parse','50623881'],text=True).strip()
O.mkdir(parents=True,exist_ok=True);R.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','scripts/t1987'])))as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,p)
oldpath=O.parent/'t2611/recipe.json';old=json.loads(oldpath.read_text());units=[]
for u in old['units']:
 cmd=[v.replace('/mnt/v/masseffect/me1-sw2/out/t2611/work',str(W)) for v in u['command']]
 for flag in ['-o','-MF']:
  cmd[cmd.index(flag)+1]=str(Path('/tmp/me1-build/t2636/objects')/(u['unit']+('.d' if flag=='-MF' else '')))
 units.append(dict(unit=u['unit'],command=cmd))
Path('/tmp/me1-build/t2636/objects').mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=sorted(p for p in (R/'renderer/base133').rglob('*') if p.is_file());names=[p.relative_to(R).as_posix() for p in files]
raw=subprocess.check_output(G+['cat-file','--batch'],input=('\n'.join(commit+':'+n for n in names)+'\n').encode());pos=0;identity=[]
for p,gp in zip(files,names):
 end=raw.index(b'\n',pos);n=int(raw[pos:end].split()[2]);pos=end+1;h=hashlib.sha256(raw[pos:pos+n]).hexdigest();pos+=n+1;assert h==sha(p);identity.append(dict(path=gp,sha256=h,blob_sha256=h))
other=json.loads((O.parent/'t2632/recipe.json').read_text());shared=[]
for u in other['units']:
 if u['unit'] not in {x['unit'] for x in units}:continue
 def norm(cmd):return [v.replace('/mnt/v/masseffect/me1-sw2/out/t2611/work','WORK').replace('/mnt/v/masseffect/me1-sw2/out/t2632/work','WORK').replace('/tmp/me1-build/t2628/objects','WORK/objects') for v in cmd]
 shared.append(dict(unit=u['unit'],commands_equal=norm(u['command'])==norm(next(x['command'] for x in old['units'] if x['unit']==u['unit']))))
(O/'recipe.json').write_text(json.dumps(dict(task='T2636',source_repo='/mnt/v/masseffect/me1-sw2',source_commit=commit,units=units,inherited_recipe=dict(path=str(oldpath),sha256=sha(oldpath)),r3_recipe=dict(path=str(O.parent/'t2632/recipe.json'),sha256=sha(O.parent/'t2632/recipe.json'),shared=shared,not_covered=[u['unit']for u in other['units'] if u['unit']not in {x['unit']for x in units}]),note='Internal headers/overlay come from exact F4, not R1/R3: reusing candidate layouts would invalidate this control.'),indent=2))
(O/'source-identity.json').write_text(json.dumps(dict(commit=commit,files=identity),indent=2))
(O/'disk.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},vhdx_bytes=233356394496),indent=2))
print('Frozen exact F4',commit,'units',len(units),'shared R3',shared,flush=True)
