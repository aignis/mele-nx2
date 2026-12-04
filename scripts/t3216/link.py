"""Compose candidate strictly from T2643 input identity plus explicit receipts."""
import json,hashlib,subprocess,shutil,shlex,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3216';B=Path('/mnt/v/masseffect/build/t3216');B.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
base=json.loads((R/'out/t2643/identity.json').read_text());selection=base['selected']['switch'].copy();cmd=base['commands']['switch'].copy();archive=json.loads((O/'archive.json').read_text());assert sha(archive['archive'])==archive['archive_sha256'];rows={}
# T3207 graphic consumers remain selected; no E3 obsolete graphic objects imported.
for row in json.loads((R/'out/t3179/objects.json').read_text())['objects']:
 if row['member'].startswith('src__') or row['member']=='backend.cpp.o':continue
 rows[row['member']]=row
for row in json.loads((R/'out/t3207/runtime-selection.json').read_text())['objects']:rows[row['member']]=row
for row in json.loads((R/'out/t3209/overlay-handoff.json').read_text())['objects']:rows[row['member']]=row
for row in json.loads((R/'out/t3213/objects.json').read_text())['objects']:rows[row['member']]=row
for row in json.loads((R/'out/t3218/overlay-handoff.json').read_text())['objects']:rows[row['member']]=row
for row in json.loads((O/'handoff.json').read_text())['objects']:rows[row['member']]=row
for row in rows.values():assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
replace={next(p for p in selection if Path(p).name=='libvideocore-f2.a'):archive['archive']};extra=[]
for name,row in rows.items():
 old=[p for p in selection if Path(p).name==name]
 if old:assert len(old)==1;replace[old[0]]=row['path']
 else:extra.append(row['path'])
for old,new in replace.items():del selection[old];selection[new]=sha(new)
for p in extra:selection[p]=sha(p)
cmd=[replace.get(a,a)for a in cmd];idx=next(i for i,a in enumerate(cmd)if a==archive['archive']);cmd[idx:idx]=extra;cmd.append('-Wl,--wrap=threadWaitForExit');cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd]
(O/'link-selection.json').write_text(json.dumps(dict(selected={'switch':selection},commands={'switch':cmd},objects=list(rows.values()),archive=archive,source_manifests=['out/t3179/objects.json','out/t3213/objects.json','out/t3216/handoff.json'],provenance='PARTIAL_DIAGNOSTIC; inherited unchanged objects retained by hash'),indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
for p,h in selection.items():assert sha(p)==h,p
os.environ.update(json.loads((R/'out/t2438-f4-switch/link-command.json').read_text())['env'])
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-4000:];print('PASS clean link',B/'switch.elf')


