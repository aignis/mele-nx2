"""Freeze integrated sources and actual final T2149 commands, without running bank."""
import pathlib,json,subprocess,tarfile,io,shutil
R=pathlib.Path('V:/masseffect/me1-sw2');O=R/'out/t2152-f2';O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert not subprocess.check_output(['git','diff','HEAD','--','renderer/base133'])
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
v=json.loads(pathlib.Path('metadata/t2149/verification.json').read_text());units=[]
for x in v['objects']:
 rec=json.loads(pathlib.Path(x['receipt'].replace('/mnt/v/','V:/')).read_text());cmd=[s.replace('/mnt/v/masseffect/me1-sw2/out/t2149-5219-walk/source','/mnt/v/masseffect/me1-sw2/out/t2152-f2/source').replace('/tmp/me1-build/t2149','/tmp/me1-build/t2152') for s in rec['command']];units.append(dict(unit=x['member'],command=cmd))
(O/'recipe.json').write_text(json.dumps(dict(task='T2152',source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',final_delivery='8c99d64355fc52b9fd3db25855214bfe566e1845',units=units),indent=2));print(commit,len(units))
