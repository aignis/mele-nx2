from pathlib import Path
import sys,struct,importlib.util,json,time
repo=Path(__file__).resolve().parents[2];sys.path.insert(0,str(repo/'tools'));from send_pad_input import elf_symbol,gdb_write
bank=Path('/home/icasula/e3-t130-bank');identity=json.loads((bank/'identity.json').read_text());binary=Path(identity['binary']);action=sys.argv[1]
if action=='capture':name='t130_capture_next';value=1
elif action=='pad':name='t130_pad_request';value=0x80000000|int(sys.argv[2],0)
else:raise SystemExit('capture | pad MASK')
a=elf_symbol(binary,name)
import os,signal
pids=json.loads((bank/'pids.json').read_text())
commands=f'set var {name} = {value}\nprintf "T130_CONTROL {name}={value}\\n"\ncontinue\n'
with (bank/'gdb-control.fifo').open('w') as f:f.write(commands)
os.kill(pids['gdb'],signal.SIGINT)
row=dict(unix=time.time(),action=action,symbol=name,address=hex(a),value=hex(value));print(row)
with (bank/'controls.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
