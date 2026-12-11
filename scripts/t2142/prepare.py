import pathlib,json,subprocess,io,tarfile,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2142-f2');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','62626b7c'],text=True).strip();assert commit.startswith('62626b7c')
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/integration/me1'],text=True).strip();assert subprocess.run(['git','merge-base','--is-ancestor',commit,remote.split()[0]]).returncode==0
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
R=O/'source'
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 dst=R/'header-overlay'/gp;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,dst)
read=lambda p:json.loads(pathlib.Path(p).read_text());audit=read('metadata/tasks/T2141/receipt.json');names=audit['closure']['minimum_demonstrated_recompile'];units=[]
prefix=read('V:/masseffect/me1-sw2/out/t2095-fetch-parser/recipe.json')['units'][0]['command'];old='/mnt/v/masseffect/me1-sw2/out/t2095-fetch-parser/source';new='/mnt/v/masseffect/me1-sw2/out/t2142-f2/source'
for u in read('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json')['units']:
 if u['group']!='renderer' or u['unit'] not in names:continue
 c=[x.replace('/tmp/me1-build/t1958/final-src',new).replace('/tmp/me1-build/t1958/final-renderer','/tmp/me1-build/t2142/objects') for x in u['command']]
 c[1:1]=[x.replace(old,new) for x in prefix if x.startswith('-I'+old)]
 units.append(dict(unit=u['unit'],command=c))
assert len(units)==3
(O/'recipe.json').write_text(json.dumps(dict(task='T2142',source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',compile_remote=remote,units=units),indent=2))
print('FROZEN',commit,len(units))
