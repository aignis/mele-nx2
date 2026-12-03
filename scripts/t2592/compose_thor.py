"""Executable OFF/ON recipe: immutable F4 OFF, two-object mathematical-ID ON.

Use --build to compile/link; otherwise validate the frozen base and write the plan.
All material required across turns is retained under --out, including sources.
"""
from pathlib import Path
import argparse,hashlib,io,json,subprocess,tarfile

R=Path('/mnt/v/masseffect/me1-sw2')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--verified',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--build',action='store_true');a=p.parse_args()
O=a.out;O.mkdir(parents=True,exist_ok=False);S=O/'source';S.mkdir()
archive=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',a.commit,'runtime','scripts/t2039','scripts/t2592','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(archive))as t:t.extractall(S,filter='data')
q=json.loads((a.verified/'receipt.json').read_text());assert q['status']=='PASS'
tested={x['path']:x['sha256']for x in q['sources']}
for path in ['runtime/bare/libm_shims.c','runtime/bare/hle_call.h','runtime/switch/source/lift_hle_route.h','scripts/t2039/sw_libc_shims.c']:
 assert sha(S/path)==tested[path],path
base=R/'out/t2438-f4-thor';identity=json.loads((base/'identity.json').read_text())
assert sha(base/'thor.elf')=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
for path,h in identity['selected']['thor'].items():assert sha(path)==h,path
old={n:next(x for x in identity['selected']['thor']if x.endswith('/'+n+'.o'))for n in ['sw_libc_shims','sw_libm_shims']}
new={path:str(O/(n+'.o'))for n,path in old.items()}
commands=[]
incs=['-I'+str(S/x)for x in ['scripts/t2039','runtime/switch/source','runtime/switch/savedata','runtime/bare']]+['-I'+str(R/x)for x in ['out/codex-imports/final','out/pd3-gen','out/lift-gen']]
for name in old:
 source=S/'scripts/t2039/sw_libc_shims.c'if name=='sw_libc_shims'else O/'sw_libm_shims.c'
 dep=O/(name+'.d');obj=O/(name+'.o')
 cmd=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH',*incs,'-c',str(source),'-o',str(obj),'-MMD','-MF',str(dep)]
 wrap=['python3',str(S/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(O/(name+'.receipt.json')),'--source-repo',str(R),'--source-commit',a.commit,'--depfile',str(dep),'--depfile-repo-root',str(S)]
 if name=='sw_libc_shims':wrap+=['--source','scripts/t2039/sw_libc_shims.c='+str(source)]
 else:
  transform=dict(name='Thor guest pointer adaptation',command=['python3',str(S/'scripts/t2592/transform_math.py'),str(S/'runtime/bare/libm_shims.c'),str(source)],script=dict(git_path='scripts/t2592/transform_math.py',local_path=str(S/'scripts/t2592/transform_math.py')),inputs=[dict(git_path='runtime/bare/libm_shims.c',local_path=str(S/'runtime/bare/libm_shims.c'))],outputs=[str(source)])
  spec=O/'math-transform.json';spec.write_text(json.dumps(transform,indent=2));wrap+=['--generated-source',str(source),'--transform-spec',str(spec)]
 commands.append(wrap+['--',*cmd])
link=[new.get(x,x.replace(str(base),str(O)))for x in identity['commands']['thor']]
plan=dict(commit=a.commit,verified_commit=q['commit'],verified_receipt_sha256=sha(a.verified/'receipt.json'),off=dict(path=str(base/'thor.elf'),sha256=sha(base/'thor.elf')),on=dict(binary=str(O/'thor.elf'),replacements=new,compile=commands,link=link),measurement='Same typed Normandy and settings; OFF/ON alternating >=8 pairs of60s; clocks/thermals, SubmitFlip/s, main CPU/frame, median/SD/MAD/range and functional witnesses. No gain without exceeding dispersion.',status='PLAN_VALIDATED_NOT_MEASURED',limits=['Old F4 inputs retained by hash; historical provenance gaps remain.','No NRO or FTP; performance unmeasured.'])
(O/'recipe.json').write_text(json.dumps(plan,indent=2))
if a.build:
 for i,cmd in enumerate(commands+[link]):
  with (O/('build-'+str(i)+'.log')).open('w')as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
 loads={x[5:].strip()for x in (O/'thor.map').read_text().splitlines()if x.startswith('LOAD ')}
 for prev,selected in new.items():assert prev not in loads and selected in loads
 for path,h in identity['selected']['thor'].items():
  if path not in new:assert path in loads and sha(path)==h
 nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(O/'thor.elf')],text=True)
 for symbol in ['me1_math_resolve','me1_math_dispatch_op','me1_math_dispatch_frame','hle_resolve_route','hle_dispatch_route']:
  assert sum(line.endswith(' '+symbol)for line in nm.splitlines())==1,symbol
 plan.update(status='BUILT_NOT_RUN_NOT_MEASURED',on_sha256=sha(O/'thor.elf'),map_sha256=sha(O/'thor.map'),selected_objects={n:sha(O/(n+'.o'))for n in old})
 (O/'recipe.json').write_text(json.dumps(plan,indent=2))
print(plan['status'])
