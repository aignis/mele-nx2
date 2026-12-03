"""Link the recovered T2561 closure with real native diagnostic providers."""
from pathlib import Path
import hashlib,json,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2732';U=Path('/home/icasula/e3-t5-f952-20261123/build');B=Path('/tmp/me1-build/t2708')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
O.mkdir(exist_ok=True);b=json.loads((R/'out/t2728/build.json').read_text());assert b['status']=='CLOSURE_COMPILED_NOT_LINKED',b['status']
old=json.loads((R/'out/t2564/link.json').read_text());mapping={}
for row in b['commands']:
 p=Path(row['output']['persistent']);assert sha(p)==row['output']['sha256'];mapping[row['output']['path'].replace('/t2708/','/t2561/')]=str(p)
# Existing external objects must match the historical link receipt.
for row in old['inputs']:
 p=Path(row['path'])
 if not str(p).startswith('/tmp/me1-build/t2561/'):
  assert sha(p)==row['sha256'],p
obj=O/'native_diagnostics.o';subprocess.run(['cc','-std=c11','-O2','-fPIC','-Wall','-Wextra','-Werror','-c',str(W/'scripts/t2708/native_diagnostics.c'),'-o',str(obj)],check=True)
cmd=[mapping.get(x,x) for x in old['command']];cmd[cmd.index('-o')+1]=str(O/'replay-control');cmd=[('-Wl,-Map,'+str(O/'replay-control.map') if x.startswith('-Wl,-Map')else x)for x in cmd];cmd.insert(cmd.index('-o'),str(obj))
p=subprocess.run(cmd,cwd=U,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);r=dict(task='T2732',command=cmd,cwd=str(U),rc=p.returncode,provider=dict(source_sha256=sha(W/'scripts/t2708/native_diagnostics.c'),object_sha256=sha(obj)),limits='Historical T2561 bank recovered; successful link alone does not establish F4/F4-22 source/layout equivalence or reproduce abortion.')
if not p.returncode:r['binary_sha256']=sha(O/'replay-control')
(O/'link.json').write_text(json.dumps(r,indent=2)+'\n');print('LINK RC',p.returncode);sys.exit(p.returncode)
