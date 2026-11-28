#!/usr/bin/env python3
"""Validate the physical NRO60 identity and symbolize only its exact ELF/anchor."""
from pathlib import Path
import argparse, hashlib, json, re, subprocess
p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--delivery',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[2];out=r/'out/t670';out.mkdir(parents=True,exist_ok=True)
d=json.loads(a.delivery.read_text());log=a.run/'emergency.log';text=log.read_text()
assert d['source_commit']=='125666cc417e602f8b988f2eb223c8c103599b14'
assert d['build_id']=='e5803184d2b971827e5a75cdf96e97d4'
ident=re.search(r'LIFT_ABORT schema=1 build=([0-9a-f]{32}) run=([0-9a-f]{32})',text)
assert ident and ident[1]==d['build_id'] and ident[2]=='1098b98bf35ae66d59e47cc7134c2ea8'
assert 'LIFT_ABORT context_end=1' in text and 'query_rc=0x0' in text
for name,v in d['symbol_artifacts'].items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==v['sha256']
elf=next(k for k in d['symbol_artifacts'] if k.endswith('.elf'));script=next(k for k in d['symbol_artifacts'] if k.endswith('symbolize.py'))
x=subprocess.run(['python3',script,'--elf',elf,'--elf-sha256',d['symbol_artifacts'][elf]['sha256'],'--log',str(log)],capture_output=True,text=True,check=True)
symbol=json.loads(x.stdout);assert symbol['load_bias']=='0x8000000' and symbol['caller_instruction']=='0x9e2884c'
assert 'lift_sync_before_lock' in symbol['symbolization'] and 'me1_io_hle' in symbol['symbolization']
regs={}
for m in re.finditer(r'LIFT_ABORT x0x([0-9a-f]+): ([^\n]+)',text):
 for i,v in enumerate(m[2].split()):regs[int(m[1],16)+i]=int(v,16)
assert regs[0]==50 and regs[1]==4
# The optimized function shares one abort instruction among rank/depth checks.
# The saved compare operands identify SERVICE50 -> IO4, not depth exhaustion.
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
dis=subprocess.run([objdump,'-d','--start-address=0x9e28440','--stop-address=0x9e28940',elf],capture_output=True,text=True,check=True).stdout
ro=subprocess.run([objdump,'-s','--start-address=0xa638da0','--stop-address=0xa638e20',elf],capture_output=True,text=True,check=True).stdout
assert regs[19]-0x8000000==0xa638de0 and 'sceAudioOutInit' in ro
(out/'physical-disassembly.log').write_text(dis+'\n'+ro)
symbol.update(source_commit=d['source_commit'],physical_run=str(a.run),log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),held_rank=regs[0],requested_rank=regs[1],saved_x19=hex(regs[19]),saved_x19_string='sceAudioOutInit',context_complete=True)
(out/'physical-symbolization.json').write_text(json.dumps(symbol,indent=2)+'\n');print(json.dumps(symbol,indent=2))
