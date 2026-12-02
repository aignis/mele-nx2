"""Run activation-only matrix and real-bridge delta; reuse sealed functional banks by hash."""
from pathlib import Path
import subprocess,json,time,hashlib,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0));H=Path(__file__).resolve().parent;P=H.parent/'t1816';O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp-active');S=O.parent/'fast-memcmp';B=Path('/tmp/me1-build/t1828');B.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
sealed=read(S/'compose-recipe.json');assert sealed['objects_ready']
for name,hash in sealed['evidence'].items():assert sha(S/name)==hash,name
before=sha(S/'compose-recipe.json');results=[]
for label,defines in [('source-default',[]),('build-OFF',['-DME1_FAST_MEMCMP_DEFAULT=0']),('build-ON',['-DME1_FAST_MEMCMP_DEFAULT=1']),('history-ON',['-DME1_FAST_MEMCMP_DEFAULT=1','-DME1_HLE_HISTORY'])]:
 for kind in ['selector','bridge']:
  old=read(S/('selector-results.json' if kind=='selector' else 'paired-results.json'))['command'];exe=B/(label+'-'+kind)
  replacements={str(P/'candidate-lift_dispatch.c'):str(H/'candidate-lift_dispatch.c'),str(P/'selector.c'):str(H/'selector.c'),str(P/'paired-fixture.c'):str(H/'activation-fixture.c'),old[-1]:str(exe)}
  cmd=[replacements.get(x,x) for x in old];cmd[1:1]=defines
  p=subprocess.run(cmd,capture_output=True,text=True);(O/(label+'-'+kind+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(label,kind,p.stderr[-2000:])
  terminal=B/(label+'-'+kind+'-'+str(time.time_ns())+'.terminal.log');run=['qemu-aarch64-static',str(exe)]+([str(terminal)] if kind=='bridge' else [])
  p=subprocess.run(run,capture_output=True,text=True,timeout=30);(O/(label+'-'+kind+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(label,kind,p.stdout+p.stderr)
  row=dict(label=label,kind=kind,returncode=p.returncode,command=cmd,stdout=p.stdout,executable_sha256=sha(exe))
  if kind=='bridge':
   t=terminal.read_text();assert 'event=activation_complete' in t and 'hle=memcmp' in t and 'returned=1' in t and 'result=0xffffffffffffffff' in t
   dest=O/(label+'-terminal.log');dest.write_text(t);row['terminal_sha256']=sha(dest)
  results.append(row);print(label,kind,p.stdout.strip().splitlines()[-1],flush=True)
assert sha(S/'compose-recipe.json')==before
(O/'bank-results.json').write_text(json.dumps(dict(results=results,sealed_recipe_sha256=before,reused_evidence=sealed['evidence'],sealed_package_unmodified=True),indent=2)+'\n')
