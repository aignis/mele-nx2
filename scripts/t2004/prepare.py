"""Freeze exact committed inputs and F0 recipes without touching active trees."""
import io,json,pathlib,subprocess,tarfile,shlex,shutil
R=pathlib.Path.cwd();O=pathlib.Path('V:/masseffect/me1-sw2/out/t2004-f2-owned-submit');O.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','runtime/switch/source','runtime/bare','scripts/t2004','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(O/'source',filter='data')
gp='renderer/base133/base/video_core/amdgpu/liverpool.h';alias=O/'header-overlay/video_core/amdgpu/liverpool.h';alias.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source'/gp,alias)
plan=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text());units=[]
for u in plan['units']:
 if u['unit'] not in ['lift_videocore_bridge.o','backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']:continue
 cmd=shlex.split(u['command']) if u['command_kind']=='shell' else u['command']
 for old,new in [('renderer/base133','renderer/base133'),('runtime/switch/source','runtime/switch/source'),('runtime/bare','runtime/bare')]:
  cmd=[a.replace('/tmp/me1-build/t1958/final-src/'+old,'/mnt/v/masseffect/me1-sw2/out/t2004-f2-owned-submit/source/'+new) for a in cmd]
 cmd[0]='/opt/devkitpro/devkitA64/bin/'+pathlib.Path(cmd[0]).name
 cmd[cmd.index('-o')+1]='/tmp/me1-build/t2004/objects/'+u['unit'];cmd[cmd.index('-MF')+1]='/tmp/me1-build/t2004/objects/'+u['unit']+'.d'
 if 'liverpool' in u['unit']:cmd.insert(1,'-I/mnt/v/masseffect/me1-sw2/out/t2004-f2-owned-submit/header-overlay')
 units.append(dict(member=u['unit'],command=cmd))
assert len(units)==3
recipe=dict(task='T2004',source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',base_commit='0f17de30d6bca785c63c52b2b29383b883f85d25',units=units,header_alias=dict(git_path=gp,path='/mnt/v/masseffect/me1-sw2/out/t2004-f2-owned-submit/header-overlay/video_core/amdgpu/liverpool.h'),research='T1982',limits=['Targeted objects and host mechanisms only; no NRO, link, FTP or physical validation.','Inherited external dependencies hashed before/after; not a hermetic rebuild.'])
(O/'recipe.json').write_text(json.dumps(recipe,indent=2));print(commit)
