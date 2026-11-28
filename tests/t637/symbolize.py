#!/usr/bin/env python3
"""Symbolize abort entry through its anchor, using a mandatory exact ELF digest.
Never feed an old candidate's ELF to a new candidate's abort report.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--elf',type=Path,required=True);p.add_argument('--elf-sha256',required=True);p.add_argument('--log',type=Path,required=True);p.add_argument('--tool-prefix',default='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-');a=p.parse_args()
assert hashlib.sha256(a.elf.read_bytes()).hexdigest()==a.elf_sha256,'ELF SHA256 mismatch'
text=a.log.read_text();ident=re.search(r'LIFT_ABORT schema=1 build=([0-9a-f]{32}) run=([0-9a-f]{32})',text);assert ident,'No abort CPU context in this log'
anchor=int(re.search(r'LIFT_ABORT anchor_pc=(0x[0-9a-f]+)',text)[1],16);caller=int(re.search(r'caller_raw=(0x[0-9a-f]+)',text)[1],16)
proc=subprocess.Popen([a.tool_prefix+'nm','-P','--defined-only',str(a.elf)],stdout=subprocess.PIPE,text=True);symbols={}
for line in proc.stdout:
 fields=line.split()
 if fields and fields[0]=='__wrap_abort':symbols[fields[0]]=int(fields[2],16)
assert proc.wait()==0 and '__wrap_abort' in symbols,'Abort anchor missing from ELF'
bias=anchor-symbols['__wrap_abort'];offset=caller-bias;assert offset>0,'Invalid caller offset'
# LR is the return address. The caller instruction is 4 bytes earlier on AArch64.
arch=subprocess.run([a.tool_prefix+'objdump','-f',str(a.elf)],capture_output=True,text=True,check=True).stdout
instruction=offset-(4 if 'aarch64' in arch else 1)
cmd=[a.tool_prefix+'addr2line','-e',str(a.elf),'-f','-C','-i',hex(instruction)]
sym=subprocess.run(cmd,capture_output=True,text=True,check=True).stdout
print(json.dumps(dict(build=ident[1],run=ident[2],elf=str(a.elf),elf_sha256=a.elf_sha256,anchor_elf=hex(symbols['__wrap_abort']),load_bias=hex(bias),caller_elf=hex(offset),caller_instruction=hex(instruction),symbolization=sym),indent=2))
