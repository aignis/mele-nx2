"""Freeze current F2 and recover the five legacy compiler commands."""
import pathlib,json,subprocess,tarfile,io,shutil
R=pathlib.Path('V:/masseffect/me1-sw2');W=pathlib.Path.cwd();O=R/'out/t2147-f2';O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','84d4b912'],text=True).strip();remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/integration/me1'],text=True).strip();assert subprocess.run(['git','merge-base','--is-ancestor',commit,remote.split()[0]]).returncode==0
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
read=lambda p:json.loads(p.read_text());a=read(W/'metadata/tasks/T2141/receipt.json');names=[x for x in a['closure']['unresolved_provenance_or_effective_headers'] if x.startswith('src__')];prefix=read(R/'out/t2142-f2/recipe.json')['units'][0]['command'];old='/mnt/v/masseffect/me1-sw2/out/t2142-f2/source';new='/mnt/v/masseffect/me1-sw2/out/t2147-f2/source';units=[]
for u in read(R/'out/t1958-rebuild/replay-plan.json')['units']:
 if u['group']!='renderer' or u['unit'] not in names:continue
 c=[x.replace('/tmp/me1-build/t1958/final-src',new).replace('/tmp/me1-build/t1958/final-renderer','/tmp/me1-build/t2147/objects') for x in u['command']]
 # Same integrated F2 header precedence as T2142; retain all per-unit flags.
 inherited=[]
 for x in prefix:
  if x.startswith('-I'+old) and x.replace(old,new) not in inherited:inherited.append(x.replace(old,new))
 c[1:1]=inherited;units.append(dict(unit=u['unit'],command=c))
assert len(units)==5
(O/'recipe.json').write_text(json.dumps(dict(task='T2147',source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',compile_remote=remote,units=units),indent=2));print(commit,len(units))
