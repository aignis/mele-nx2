import io,json,pathlib,subprocess,tarfile,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2068-f2');O.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/e2/t2068-f2'],text=True).strip();assert remote.split()[0]==commit
assert not subprocess.check_output(['git','status','--porcelain'])
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','runtime/switch/source','runtime/bare','scripts/t1987/compile_with_receipt.py','scripts/t2068'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 dst=O/'source/header-overlay'/gp;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,dst)
units={}
for task,old in [('t2003','t2003-f2-diagnostics'),('t2004','t2004-f2-owned-submit'),('t2040','t2040-f2-first-page')]:
 recipe=json.loads(pathlib.Path('metadata/'+task+'/recipe.json').read_text())
 for u in recipe['units']:
  name=u.get('unit',u.get('member'));cmd=u['command']
  cmd=[a.replace('/mnt/v/masseffect/me1-sw2/out/'+old+'/source','/mnt/v/masseffect/me1-sw2/out/t2068-f2/source').replace('/mnt/v/masseffect/me1-sw2/out/'+old+'/header-overlay','/mnt/v/masseffect/me1-sw2/out/t2068-f2/source/header-overlay').replace('/tmp/me1-build/'+task,'/tmp/me1-build/t2068') for a in cmd]
  cmd.insert(1,'-I/mnt/v/masseffect/me1-sw2/out/t2068-f2/source/header-overlay')
  if name=='src__video_core__renderer_vulkan__vk_rasterizer.cpp.o':cmd.insert(1,'-I/mnt/v/masseffect/me1-sw2/out/t2068-f2/source/renderer/base133/base')
  units[name]=dict(unit=name,command=cmd)
(O/'recipe.json').write_text(json.dumps(dict(task='T2068',source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',compile_remote=remote,units=list(units.values()),banks='Inherited PASS T2003/T2004/T2040, not rerun',limits=['Targeted provenance only; no global PASS, no NRO or physical claim']),indent=2))
print(commit,len(units))
