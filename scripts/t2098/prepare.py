"""Freeze accepted cumulative commit and rebase T2094 six-consumer commands."""
import io,json,pathlib,subprocess,tarfile,shutil
R=pathlib.Path.cwd();O=pathlib.Path('V:/masseffect/me1-sw2/out/t2098-f2');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'])
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/e2/t2098-f2-ranges'],text=True).strip();assert remote.split()[0]==commit
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t1987','scripts/t2068','scripts/t2098']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 dst=O/'source/header-overlay'/gp;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,dst)
prep=json.loads(pathlib.Path('metadata/t2094/preparation.json').read_text());units=[]
for u in prep['affected']:
 cmd=[a.replace('/mnt/v/masseffect/me1-sw2/out/t2068-f2/source','/mnt/v/masseffect/me1-sw2/out/t2098-f2/source').replace('/tmp/me1-build/t2068','/tmp/me1-build/t2098').replace('/mnt/v/masseffect/me1-sw2/out/t2096-liverpool-include/include','/mnt/v/masseffect/me1-sw2/out/t2098-f2/source/renderer/base133/layers/01') for a in u['command']]
 units.append(dict(unit=u['unit'],command=cmd))
assert len(units)==6
(O/'recipe.json').write_text(json.dumps(dict(task='T2098',source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',compile_remote=remote,units=units),indent=2))
print('FROZEN',commit,len(units))
