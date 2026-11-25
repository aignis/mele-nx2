from pathlib import Path
import fcntl,json,os,subprocess,sys,time
r=Path(__file__).resolve().parents[2];o=r/'out/t118';lock=Path('/home/icasula/qemu-bank.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
rows=subprocess.run(['pgrep','-x','qemu-aarch64-st'],capture_output=True,text=True);assert rows.returncode==1,'QEMU_BUSY'
state=dict(owner='E2 T119 graphical09',pid=os.getpid(),output=str(o/'qemu'),exclusive=True);lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush();os.fsync(lock.fileno());(o/'qemu-reservation.json').write_text(json.dumps(state,indent=2))
try:
 p=subprocess.run(['python3','-u','-B',str(r/'scripts/e2_t8b_gate_run.py'),str(o/'qemu'),'candidate-run']);(o/'qemu-exit.json').write_text(json.dumps(dict(returncode=p.returncode)));raise SystemExit(p.returncode)
finally:
 lock.seek(0);before=json.load(lock);assert before['owner']==state['owner'] and before['pid']==os.getpid()
 end=dict(owner=None,status='released',previous_owner=state['owner'],pid=None,next='E1 coordinated bank');lock.seek(0);lock.truncate();json.dump(end,lock);lock.flush();os.fsync(lock.fileno());(o/'qemu-release.json').write_text(json.dumps(end,indent=2));fcntl.flock(lock,fcntl.LOCK_UN)
