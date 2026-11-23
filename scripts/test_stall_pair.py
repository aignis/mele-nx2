"""Synthetic controls for snapshot completeness, provenance and unknown data."""
import argparse, json
from pathlib import Path
from check_stall_pair import compare

BUILD='ME1-STALL-CONTROL'
START = f'COMBINED_BOOT build={BUILD} entry=0x80 visual=unverified\nCOMBINED_INIT_MAIN build={BUILD}\nCOMBINED_RUNTIME_THREAD build={BUILD}\nCOMBINED_CONTEXT build={BUILD} same_main=1 cpu=0x1234 quota=1000\n'
PROGRESS=f'COMBINED_PROGRESS build={BUILD} hle=100 switches=20 submitflip=10 visual=unverified\n'
def group(seq,tick,cpu):
 return (f'STALL_SAMPLE build={BUILD} seq={seq} tick_begin={tick} tick_end={tick+1} tick_hz=100 runtime_handle=0x77 cpu_rc=0x0 cpu_ticks={cpu} blocks=9 worker_valid=1 worker_busy=0 worker_seq=10 worker_flip=10 worker_mark=3 worker_wall_ns=100 worker_result=0\n'
 +f'STALL_SLOT build={BUILD} seq={seq} slot=-1 blocks=9 last_indirect=0xabc\n'
 +f'STALL_END build={BUILD} seq={seq} io_ok=1 tick={tick+2}\n')
def run(out):
 out.mkdir(parents=True,exist_ok=False); first=START+PROGRESS+group(1,100,5)+PROGRESS
 second=first+group(2,2200,5)+PROGRESS
 results=[]
 def check(name,a,b,positive=False):
  for label,text in [('first',a),('second',b)]: (out/(name+'-'+label+'.partial')).write_bytes(text if isinstance(text,bytes) else text.encode())
  try: r=compare(a if isinstance(a,bytes) else a.encode(),b if isinstance(b,bytes) else b.encode(),BUILD,'CONTROL-0000')
  except (ValueError,UnicodeError) as e:
   assert not positive,(name,str(e));results.append({'case':name,'rejected':True,'reason':str(e)});return
  assert positive,name
  (out/(name+'.json')).write_text(json.dumps(r,indent=2));results.append({'case':name,'accepted':True})
 check('positive-idle-cpu',first,second,True)
 check('positive-growing-cpu',first,second.replace('cpu_ticks=5 blocks=9 worker_valid=1 worker_busy=0 worker_seq=10 worker_flip=10 worker_mark=3 worker_wall_ns=100 worker_result=0\nSTALL_SLOT build='+BUILD+' seq=2','cpu_ticks=6 blocks=9 worker_valid=1 worker_busy=0 worker_seq=10 worker_flip=10 worker_mark=3 worker_wall_ns=100 worker_result=0\nSTALL_SLOT build='+BUILD+' seq=2'),True)
 check('progress-resumes-after-selected-window',first,second+PROGRESS.replace('hle=100','hle=101'),True)
 mutations={
  'cpu-unknown':second.replace('cpu_rc=0x0','cpu_rc=0x9'),
  'handle-absent':second.replace('runtime_handle=0x77','runtime_handle=0x0'),
  'worker-busy':second.replace('worker_valid=1 worker_busy=0','worker_valid=0 worker_busy=1'),
  'worker-invalid':second.replace('worker_valid=1','worker_valid=0'),
  'io-failed':second.replace('io_ok=1','io_ok=0'),
  'missing-trailer':second.replace(f'STALL_END build={BUILD} seq=2 io_ok=1 tick=2202\n',''),
  'slot-loss':second.replace(f'STALL_SLOT build={BUILD} seq=2 slot=-1 blocks=9 last_indirect=0xabc\n',''),
  'slot-duplicate':second.replace(f'STALL_SLOT build={BUILD} seq=2 slot=-1 blocks=9 last_indirect=0xabc\n',f'STALL_SLOT build={BUILD} seq=2 slot=-1 blocks=9 last_indirect=0xabc\n'*2),
  'mixed-build':second.replace(f'STALL_END build={BUILD} seq=2',f'STALL_END build=wrong seq=2'),
  'run-concat':second+START,
  'sequence-gap':second.replace('seq=2','seq=3'),
  'short-interval':second.replace('2200','1200').replace('2201','1201').replace('2202','1202'),
  'adjacent-progress-change':second[:-len(PROGRESS)]+PROGRESS.replace('hle=100','hle=101'),
  'unbracketed-tail':second[:-len(PROGRESS)],
  'truncated-tail':second+'STALL_',
  'nul':second+'EXTRA \0\n',
  'cpu-zero-context':second.replace('cpu=0x1234','cpu=0x0'),
  'invalid-utf8':second.encode()+b'EXTRA \xff\n',
  'no-new-group':first,
  'nonprefix':second.replace('hle=100','hle=101',1),
  'cpu-regression':first+group(2,2200,4)+PROGRESS,
 }
 # Keep the first snapshot consistent for mutations that change its prefix so the parser, not just prefix check, is tested.
 for name,text in mutations.items():
  a=first
  if isinstance(text,str) and name in ('cpu-unknown','handle-absent','worker-busy','worker-invalid','io-failed','cpu-zero-context'): a=text.split(f'STALL_SAMPLE build={BUILD} seq=2',1)[0]
  check(name,a,text)
 (out/'results.json').write_text(json.dumps({'status':'PASS','scope':'synthetic pair controls, no Horizon','cases':results},indent=2))
 assert json.loads((out/'positive-growing-cpu.json').read_text())['delta_cpu_ticks']==1
 print('STALL_PAIR_CONTROLS_PASS',len(results))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out)
