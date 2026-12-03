"""Run the identical directed protocol on ARM hardware or QEMU; keep raw traces."""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
SCENARIOS=['sequential','pair_empty','pair_wrap','pair_pressure','reenter','callback_room','callback_pressure']
def run(package,out,qemu=False,rounds=1000,repeats=3):
 out.mkdir(parents=True,exist_ok=True);rows=[]
 for mode in ['F3_AF','relaxed','T2390']:
  binary=package/mode
  for repeat in range(repeats):
   for scenario in SCENARIOS:
    trace=out/(mode+'-'+scenario+'-'+str(repeat)+'.log')
    cmd=(['qemu-aarch64-static','-cpu','max'] if qemu else [])+[str(binary.resolve()),scenario,str(rounds),str(repeat%2)]
    start=time.monotonic()
    try:
     with trace.open('w') as f:proc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=12)
     rc=proc.returncode
    except subprocess.TimeoutExpired:rc='HOST_TIMEOUT'
    text=trace.read_text();expected=124 if scenario=='callback_pressure' else 0
    assert rc==expected,(mode,scenario,rc,str(trace))
    marker='WATCHDOG callback_waits_for_own_consumer' if scenario=='callback_pressure' else ('RESULT callback_with_room_pass=1' if scenario=='callback_room' else 'RESULT sequential_pass=1' if scenario=='sequential' else 'RESULT ownership_collision=1')
    assert marker in text,(mode,scenario,text[-1000:])
    rows.append(dict(mode=mode,scenario=scenario,repeat=repeat,returncode=rc,elapsed_s=time.monotonic()-start,trace=str(trace),sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),result=[l for l in text.splitlines() if l.startswith(('RESULT','WATCHDOG'))]))
 # Directed scheduling yields identical witnesses, including failures, for all modes.
 for scenario in SCENARIOS:
  signatures={tuple(r['result']) for r in rows if r['scenario']==scenario};assert len(signatures)==1,(scenario,signatures)
 result=dict(task='T2395',status='PASS_BANK_WITH_SHARED_COUNTEREXAMPLES',qemu=qemu,rounds=rounds,repeats=repeats,rows=rows,attribution='Ownership collisions and callback-pressure watchdog are shared with F3_AF; not F4 regressions. Sequential conditional protocol succeeds in all variants.',limits=['Directed scheduler orders reservation snapshots; not a weak-memory test','No claim that these overlapping or recursive producers are reachable in ME1','Reservation algebra is the T2363 projection, not full guest enqueue execution','No ring safety or hardware memory-order acceptance'])
 (out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',len(rows),'directed runs; shared F3/relaxed/T2390 witnesses')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=Path(__file__).parent);p.add_argument('--out',type=Path,required=True);p.add_argument('--qemu',action='store_true');p.add_argument('--rounds',type=int,default=1000);p.add_argument('--repeats',type=int,default=3);a=p.parse_args();run(a.package,a.out,a.qemu,a.rounds,a.repeats)
