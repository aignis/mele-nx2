"""Freeze accepted T3216 inputs and replace only receipted T3224 objects."""
import json,hashlib,subprocess,shlex,os,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3228';O.mkdir(exist_ok=True);B=Path('/mnt/v/masseffect/build/t3228');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
base=json.loads((R/'out/t3216/link-selection.json').read_text());d=json.loads((R/'out/t3224/switch/handoff.json').read_text());rows=[]
for r in d['objects']:
 obj=r['object'];rec=json.loads(Path(r['receipt']).read_text());assert sha(obj['path'])==obj['sha256']==rec['object']['sha256'] and rec['compile_returncode']==0
 for src in rec['sources']:
  assert src['git_blob_sha256']==src['sha256_before']==src['sha256_after'];blob=subprocess.check_output(G+['show','2d536466:'+src['git_path']]);assert hashlib.sha256(blob).hexdigest()==src['git_blob_sha256']
 rows.append(dict(member=obj['name'],path=obj['path'],sha256=obj['sha256'],receipt=r['receipt'],receipt_sha256=sha(r['receipt'])))
optional=R/'out/t3226/handoff.json';lock='PARTIAL: T3226 object/receipt not available at selection'
if optional.exists():
 q=json.loads(optional.read_text())
 for r in q['objects']:assert sha(r['path'])==r['sha256'] and sha(r['receipt'])==r['receipt_sha256'];rows.append(r)
 lock='T3226 included'
selection=base['selected']['switch'];replace={}
for row in rows:
 old=next(p for p in selection if Path(p).name==row['member']);replace[old]=row['path'];del selection[old];selection[row['path']]=row['sha256'];base['objects']=[r for r in base['objects']if r['member']!=row['member']]+[row]
cmd=[replace.get(a,a)for a in base['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd];base['commands']['switch']=cmd;base['LOCK_coverage']=lock;base['T3224_source_delta']='2d536466';(O/'link-selection.json').write_text(json.dumps(base,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
for p,h in selection.items():assert sha(p)==h,p
os.environ.update(json.loads((R/'out/t2438-f4-switch/link-command.json').read_text())['env']);p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:];print('PASS clean link',lock)
