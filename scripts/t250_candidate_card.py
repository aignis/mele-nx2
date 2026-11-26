#!/usr/bin/env python3
"""Generate the shared T250 candidate card; verify available artifacts before listing."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,required=True)
p.add_argument('--manifest',action='append',default=[],help='Additional delivery manifest for 24,25,26')
a=p.parse_args()
base=Path('/home/icasula')
paths=list((base/'e2-t219-nro21/dist').glob('*.delivery.json'))+list((base/'e2-t221-nro22/dist').glob('*.delivery.json'))+list((base/'e2-t238-nro23/dist').glob('*.delivery.json'))
paths += [Path(x) for x in a.manifest]
found={}
for path in paths:
 d=json.loads(path.read_text());n=int(d['target'].split('-')[0]);assert n in [21,22,23,24,25,26]
 item=d['nro'];f=Path(item['path']);assert f.stat().st_size==item['bytes'],str(f)
 assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256'],str(f)
 found[n]=dict(number=n,status='ARTIFACT_VERIFIED',manifest=str(path),target=d['target'],nro=item,gates=d['gates'],pc_comparison=d.get('pc_comparison'),physical='PENDING current run; retain build/run logs')
entries=[]
for n in [26,24,25,21,22,23]:
 entries.append(found.get(n,dict(number=n,status='WAITING_BANKS_AND_COMPOSITION',depends_on=[21,24,25] if n==26 else ['E1 recovery bank' if n==24 else 'E3 suballocation bank'])))
result=dict(task='T250',base19='313d3753c09c6774435b426213eb1847ab08fcd0',order=[26,24,25,21,22,23],candidates=entries,protocol=['Run available candidates in listed order; preserve19 control.', 'Record build/run, launch mode, failure or progress, memory and retirement logs.', 'For26 verify adaptive growth, recovery and suballocation together; standalone PASS is insufficient.', 'PC/QEMU fixtures do not establish Horizon or ten minutes in first scene.'])
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
print('PASS verified candidates',sorted(found),'card',a.output)
