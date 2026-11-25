#!/usr/bin/env python3
"""Close a completed bank reservation; preserve the flock inode for the next owner."""
import argparse,fcntl,json,os,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--lock',type=Path,default=Path('/home/icasula/qemu-bank.lock'));p.add_argument('--owner',required=True);p.add_argument('--pid',type=int,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--next',required=True);a=p.parse_args()
with a.lock.open('r+') as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 before=json.load(f)
 assert before['owner']==a.owner and before['pid']==a.pid and before['output']==str(a.output),'RESERVATION_OWNER_MISMATCH'
 try:os.kill(a.pid,0)
 except ProcessLookupError:pass
 else:raise SystemExit('OWNER_PROCESS_STILL_ALIVE')
 summary=json.loads((a.output/'summary.json').read_text());assert summary['status']=='PASS' and summary['ime_passes']==5 and summary['completed']==5
 receipt={'status':'RELEASED','previous':before,'owner_verified':True,'previous_process_absent':True,'exclusive_flock_acquired':True,'next':a.next,'released_unix_time':time.time(),'mechanism':'exclusive nonblocking flock, owner check, metadata close, LOCK_UN; lock inode preserved'}
 f.seek(0);f.truncate();json.dump({'owner':None,'status':'released','previous_owner':a.owner,'previous_pid':a.pid,'next':a.next},f);f.write('\n');f.flush();os.fsync(f.fileno())
 a.receipt.parent.mkdir(parents=True,exist_ok=True);a.receipt.write_text(json.dumps(receipt,indent=2)+'\n');fcntl.flock(f,fcntl.LOCK_UN)
print('WINDOW_RELEASED',a.next)
