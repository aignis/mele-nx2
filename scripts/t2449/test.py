"""Offline identity tests and real ARM64 snapshot reader against a sparse memory fixture."""
import json,sys,tempfile,struct,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2432'))
from collect import associate_window, STRIDE

def main():
 slot=dict(slot=2,stable=True,fn=1,arg=2,state=1,pthread=3,generation=4,tid=7)
 before=dict(slot,snapshot='before');after=dict(slot,snapshot='after')
 tb=dict(task_snapshot='before',tid=7,start_ticks=9,time=10)
 ta=dict(task_snapshot='after',tid=7,start_ticks=9,time=20)
 hit=dict(hit=1,tid=7,time=12)
 def rows(a=after,t=ta,extra=()): return [before,a,tb,t,hit,*extra]
 def reason(rs):return associate_window(rs)[0]
 assert reason(rows())['association']=='slot'
 assert reason(rows(t=dict(ta,start_ticks=10)))['reason']=='tid_lifetime_unproven'
 assert reason(rows(a=dict(after,generation=5)))['reason']=='generation_changed'
 assert reason(rows(a=dict(after,stable=False)))['reason']=='snapshot_unstable'
 assert reason(rows(a=dict(after,pthread=4)))['reason']=='slot_changed'
 assert reason(rows(extra=[dict(before,slot=3),dict(after,slot=3)]))['reason']=='slot_identity_ambiguous'
 assert reason(rows(extra=[tb]))['association']=='discard'
 assert reason(rows(extra=[before]))['reason']=='duplicate_slot_snapshot'
 assert reason(rows(t=dict(ta,time=11)))['association']=='discard'
 assert reason([before,tb,ta,hit])['reason']=='slot_missing'
 # The actual C snapshot code, not a Python model: tid at +208; decoy at +64.
 with tempfile.TemporaryDirectory(prefix='t2449-') as tmp:
  mem=Path(tmp)/'mem'
  with mem.open('wb') as f:
   f.truncate(48*STRIDE+4096)
   start=2*STRIDE+1472;pthread=1024
   for off,value,width in [(0,1,8),(8,2,8),(48,4,8),(56,1,4),(112,pthread,8)]:
    f.seek(start+off);f.write(value.to_bytes(width,'little'))
   f.seek(pthread+208);f.write(struct.pack('<I',7))
   f.seek(pthread+64);f.write(struct.pack('<I',999))
  p=subprocess.run(['qemu-aarch64-static',sys.argv[1],'--snapshot-file',str(mem),'0'],capture_output=True,check=True)
  snapshots=[json.loads(r) for r in p.stdout.splitlines()]
  s=snapshots[2];assert s['tid']==7 and s['stable'] and s['generation']==4
  assert not snapshots[0]['stable']
 print('PASS valid identity; reused TID, changed generation/pthread, unstable/missing/duplicate/ambiguous snapshots and time cuts rejected; ARM64 reads +208 and ignores decoy')
if __name__=='__main__':main()
