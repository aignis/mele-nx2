import json,subprocess,argparse
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('--elf',required=True);P.add_argument('--map',required=True);P.add_argument('--delta',required=True);P.add_argument('--output',required=True);a=P.parse_args()
# Run within WSL; delta JSON explicitly maps old full LOAD line to approved new line.
R=Path('/mnt/v/masseffect/me1-sw2');base=json.loads((R/'out/night-20261201/T1919-C-preparation/baseline-loads.json').read_text());delta=json.loads(Path(a.delta).read_text());assert set(delta)<=set(base)
for old in delta:assert Path(old[5:]).name not in ['lift_heap.o','lift_heap_core.o']
expected=[delta.get(x,x) for x in base];actual=[x.strip() for x in Path(a.map).open() if x.startswith('LOAD ')]
assert len(actual)==554 and actual==expected,'LOAD omission/order/unexplained delta'
for name in ['lift_heap.o','lift_heap_core.o']:assert sum(Path(x[5:]).name==name for x in actual)==1
raw=subprocess.check_output(['/usr/bin/llvm-nm-19','-g',a.elf],text=True)
required=['lift_heap_dispatch','__wrap_nvIoctl','__wrap_nvIoctl2','__wrap_pthread_create'];symbols={}
for name in required:
 rows=[x.split() for x in raw.splitlines() if x.split() and x.split()[-1]==name]
 assert len(rows)==1 and len(rows[0])==3 and rows[0][1]=='T' and int(rows[0][0],16)!=0,(name,rows)
 symbols[name]=rows[0]
Path(a.output).write_text(json.dumps({'status':'PASS_STATIC_HEAP_LOAD_SYMBOL_GATE','loads':554,'explicit_deltas':delta,'symbols':symbols,'functional_capture':'NOT_ESTABLISHED','review_ISA':'PENDING'},indent=2)+'\n')
