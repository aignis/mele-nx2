from pathlib import Path
import subprocess,json,time,hashlib,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
H=Path(__file__).resolve().parent;P=H/'baseline/t1816';O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-strlen');B=Path('/tmp/me1-build/t1833');B.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=O.parent/'fast-memcmp';binding=json.loads((base/'bank-binding.json').read_text())
for group in ['production_providers','bank_sources']:
 for key,row in binding[group].items():
  path=row['path'] if isinstance(row,dict) else key;expected=row['sha256'] if isinstance(row,dict) else row
  assert sha(path)==expected,path
assert sha('/tmp/me1-build/t1816/shim-linux.o')=='9580954a4b6943030372534b25c22f8446f9e4ccb8e14e3bf456f01b4f76e3b2'
rows=[]
for label,defs in [('source-default',[]),('OFF',['-DME1_FAST_STRLEN_DEFAULT=0']),('ON',['-DME1_FAST_STRLEN_DEFAULT=1']),('history',['-DME1_FAST_STRLEN_DEFAULT=1','-DME1_HLE_HISTORY'])]:
 for kind in ['selector','bridge']:
  old=json.loads((base/('selector-results.json' if kind=='selector' else 'paired-results.json')).read_text())['command'];cmd=[]
  for x in old:
   if '/scripts/t1816/' in x:
    name=x.split('/scripts/t1816/')[1]
    if name=='candidate-lift_dispatch.c':x=str(H/name)
    elif name in ['selector.c','paired-fixture.c']:x=str(H/('selector.c' if kind=='selector' else 'bridge.c'))
    elif name=='callback.S':x=str(H/name)
    else:x=x.split('/scripts/t1816/')[0] if False else ('-I' if x.startswith('-I') else '')+str(P/name)
   cmd.append(x)
  cmd[1:1]=defs;cmd[-1]=str(B/(label+'-'+kind));p=subprocess.run(cmd,capture_output=True,text=True);(O/(label+'-'+kind+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
  terminal=B/(label+'-'+str(time.time_ns())+'.terminal');run=['qemu-aarch64-static',cmd[-1]]+([str(terminal)] if kind=='bridge' else []);p=subprocess.run(run,capture_output=True,text=True,timeout=60);(O/(label+'-'+kind+'.log')).write_text(p.stdout+p.stderr);print(label,kind,p.returncode,p.stdout[-1000:],p.stderr[-1000:],flush=True);assert p.returncode==0
  row=dict(label=label,kind=kind,command=cmd,stdout=p.stdout,sha256=sha(cmd[-1]))
  if kind=='bridge':
   t=terminal.read_text();assert 'event=strlen_complete' in t and 'hle=strlen' in t and 'returned=1' in t;(O/(label+'-terminal.log')).write_text(t);row['terminal_sha256']=sha(terminal)
  rows.append(row)
(O/'bank-results.json').write_text(json.dumps(dict(results=rows,reused_binding_sha256=sha(base/'bank-binding.json')),indent=2)+'\n')
