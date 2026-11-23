from pathlib import Path
import subprocess,re,json
root=Path.home()/'e3-t5-f952-20261123';out=root/'submit-fault-v2';out.mkdir(exist_ok=False)
log=(root/'fullcap-run-v5/stdout.log').read_text();base=int(re.search(r'REPLAY_MODULE base=(0x[0-9a-f]+)',log).group(1),16);pc=int(re.search(r'code address (0x[0-9a-f]+): Read from address 0x0',log).group(1),16);offset=pc-base
cmd=['llvm-addr2line-19','-e',str(root/'t5_fullcap_metadata_v3'),'-f','-C','-i',hex(offset)];r=subprocess.run(cmd,capture_output=True,text=True);(out/'symbolized.log').write_text(r.stdout+r.stderr)
report=dict(module_base=hex(base),code_address=hex(pc),elf_offset=hex(offset),read_address='0x0',command=cmd,exit=r.returncode,symbolized=r.stdout);(out/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
