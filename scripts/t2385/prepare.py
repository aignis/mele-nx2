"""Prepare Thor F4; optional runtime-only 4.2 delta uses T2352 receipt gate. No device access."""
import argparse,json,subprocess,sys,shlex
from pathlib import Path
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2352'))
from compose import read,sha,ROOT
BASE='2eb5df455b7f4e086a3a24eeda6a9637735d3591'
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--delta');a=p.parse_args();out=Path(a.output)
subprocess.run(['python3',str(W/'scripts/t2354/prepare_link.py'),'--output',str(out)],check=True)
m=read(out/'identity.json');m.update(task='T2385',integration_base=BASE,status='PREPARED_NOT_RUN')
if a.delta:
 # T2352 validates protected corpus/dispatch, runtime receipts, their digests and sources.
 d=read(a.delta);assert d['integration_base']==BASE
 for row in d['targets'].get('thor',[]):
  name=Path(row['previous']).name.lower()
  assert not name.endswith('.a') and not any(x in name for x in ('video','render')), 'Protected renderer/archive'
 subprocess.run(['python3',str(W/'scripts/t2352/compose.py'),'--output',str(out/'delta-validation'),'--delta',a.delta],check=True)
 validated=read(out/'delta-validation/identity.json');changes=validated['changes']['thor']
 old=shlex.join(m['commands']['thor'])
 for prev,new in changes.items():
  assert prev in m['selected']['thor'];del m['selected']['thor'][prev]
  m['selected']['thor'][new]=validated['selected']['thor'][new]
 m['commands']['thor']=[changes.get(t,t) for t in m['commands']['thor']]
 for token in m['commands']['thor']:
  if token.startswith('@'):
   rsp=Path(token[1:]);rsp.write_text('\n'.join(shlex.quote(changes.get(t,t)) for t in shlex.split(rsp.read_text()))+'\n')
 script=out/'run-thor.sh';script.write_text(script.read_text().replace(old,shlex.join(m['commands']['thor'])))
 m['runtime_delta']=changes;m['runtime_delta_sha256']=sha(a.delta)
(out/'identity.json').write_text(json.dumps(m,indent=2)+'\n')
print('T2385_PREPARED_NO_DEVICE')
