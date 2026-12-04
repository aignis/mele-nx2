"""Clean final link with complete renderer archive and mandatory ABI consumer gate."""
import json,subprocess,hashlib,os,shlex,importlib.util
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3280';B=Path('/mnt/v/masseffect/build/t3280');B.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=json.loads((R/'out/t3264/link-selection.json').read_text());h=json.loads((O/'handoff.json').read_text());replacements={d['archive']['archive']:h['archive']['archive']};extra=[]
for row in h['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 if row['member'].endswith('.cpp.o'):continue
 old=[p for p in d['selected']['switch']if Path(p).name==row['member']]
 if old:assert len(old)==1;replacements[old[0]]=row['path']
 else:extra.append(row['path'])
for old,new in replacements.items():del d['selected']['switch'][old];d['selected']['switch'][new]=sha(new)
for p in extra:d['selected']['switch'][p]=sha(p)
d['objects']=[x for x in d['objects']if x['member'] not in {r['member']for r in h['objects']}]+h['objects'];d['archive']=h['archive'];cmd=[replacements.get(a,a)for a in d['commands']['switch']];idx=cmd.index(h['archive']['archive']);cmd[idx:idx]=extra;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd];d['commands']['switch']=cmd;d['source_commit']=h['commit']
spec=importlib.util.spec_from_file_location('gate',W/'scripts/t3279/check_composition.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);v=gate.check(d,json.loads((W/'scripts/t3279/layout-header-hashes.json').read_text()));symbols=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-A','-S','--defined-only',h['archive']['archive']],text=True);lines=[l for l in symbols.splitlines() if l.endswith(' _ZN2T87Profile9snapshotsE')];assert len(lines)==3 and len({l.split()[-3] for l in lines})==1,lines;v['snapshot_symbols']=lines;(O/'layout-gate.json').write_text(json.dumps(v,indent=2));(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
for p,digest in d['selected']['switch'].items():assert sha(p)==digest
os.environ.update(json.loads((R/'out/t2438-f4-switch/link-command.json').read_text())['env']);p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3280').replace('T3158-T3232-ME1.nro','T3280-OFF-IMAGE-ME1.nro');exec(compile(s,'T3280 package','exec'),dict(__file__=str(W/'scripts/t3280/link.py')));print('PASS full renderer layout gate, selected hashes, clean run-link and check_nro')
