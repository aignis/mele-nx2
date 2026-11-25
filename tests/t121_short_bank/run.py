from pathlib import Path
import sys,os,json,fcntl,time,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t121';script=r/'tests/t84_qemu/run.py'
lock=Path('/home/icasula/qemu-bank.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=json.loads(Path('/home/icasula/qemu-bank.lock').read_text());assert old.get('owner') is None,'RESERVATION_NOT_RELEASED'
text=script.read_text();oldline="lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)";assert text.count(oldline)==1;text=text.replace(oldline,'lock=RESERVED_LOCK')
sys.path.insert(0,str(script.parent));results=[]
try:
 for mode in ['normal','hang']:
  sys.argv=[str(script),'--build',str(out/'build.json'),'--out',str(out/mode),'--variant','T121-short-'+mode,'--seeds','101','--cpus','0,1,2,3,4,5','--budget','180','--stall','120','--fixture-only','--owner','E2 T121']
  if mode=='hang':sys.argv+=['--hang-at','1']
  ns=dict(__name__='__main__',__file__=str(script),RESERVED_LOCK=lock)
  try:exec(compile(text,str(script),'exec'),ns)
  except SystemExit as e:
   assert e.code==0,(mode,e.code)
  result=json.loads((out/mode/'summary.json').read_text());results.append(result)
 (out/'summary.json').write_text(json.dumps(results,indent=2)+'\n');print('T121_BOTH_PATHS_PASS',flush=True)
finally:
 lock.seek(0);before=json.load(lock)
 if before.get('owner')=='E2 T121' and before.get('pid')==os.getpid():
  end=dict(owner=None,status='released',previous_owner='E2 T121',pid=None,next='E1 multicore five seeds',owner_verified=True)
  lock.seek(0);lock.truncate();json.dump(end,lock);lock.flush();os.fsync(lock.fileno());(out/'reservation-release.json').write_text(json.dumps(end,indent=2))
 fcntl.flock(lock,fcntl.LOCK_UN);lock.close();print('T121_RELEASED_TO_E1',flush=True)
