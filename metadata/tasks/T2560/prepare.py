"""Prepare E2 link response; no compilation/linking and never overwrites input."""
from pathlib import Path
import argparse,json,hashlib,shlex
p=argparse.ArgumentParser();p.add_argument('input_rsp',type=Path);p.add_argument('output_rsp',type=Path);p.add_argument('--mode',choices=['candidate','reference'],default='candidate');p.add_argument('--root',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'));a=p.parse_args()
r=json.loads(Path(__file__).with_name('recipe.json').read_text())
for mode in ['candidate','reference']:
 path=a.root/r[mode];assert hashlib.sha256(path.read_bytes()).hexdigest()==r[mode+'_sha256'],path
assert a.input_rsp.resolve()!=a.output_rsp.resolve();assert not a.output_rsp.exists()
s=a.input_rsp.read_text();ref=str(a.root/r['reference']);candidate=str(a.root/r['candidate'])
# F4 places the renderer archive on the link command, outside switch.rsp.
lines=[line for line in s.splitlines() if ref in line]
assert len(lines)==1, 'Supply full F4 run-switch.sh, not its guest-only switch.rsp'
import re
command=lines[0];removed=[]
if a.mode=='candidate':
 command=command.replace(ref,candidate)
 def remove(m):removed.append(m.group(0));return ''
 command=re.sub(r'[^\s]+/(?:backend\.cpp\.o|src__video_core__amdgpu__liverpool\.cpp\.o)(?=\s|$)',remove,command)
# Preserve original guest response and all flags; isolate the output ELF/log.
command=re.sub(r' -o [^\s]+', ' -o '+str(a.output_rsp.with_suffix('.elf')),command)
command=command.split(' > ')[0]+' > '+str(a.output_rsp.with_suffix('.log'))+' 2>&1'
s='#!/bin/sh\nset -eu\ncd '+str(a.input_rsp.resolve().parent)+'\n'+ '\n'.join(line for line in a.input_rsp.read_text().splitlines() if line.startswith('export '))+'\n'+command+'\n'
with a.output_rsp.open('x') as f:f.write(s)
print(json.dumps(dict(mode=a.mode,script=str(a.output_rsp),removed_overrides=removed,sha256=hashlib.sha256(s.encode()).hexdigest())))
