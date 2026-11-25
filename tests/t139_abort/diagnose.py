from pathlib import Path
import subprocess,os,json,time,socket,fcntl,signal,threading,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=Path('/home/icasula/e1-t139-diagnosis');OUT.mkdir(exist_ok=False)
ORIGINAL=Path('/home/icasula/e2-t135-combined/out/t135/qemu-run/five-seeds/101')
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock.seek(0);old=json.load(lock);assert old.get('owner') is None
for p in Path('/proc').iterdir():
 if p.name.isdigit():
  try:assert not Path(os.fsdecode((p/'cmdline').read_bytes().split(b'\0')[0])).name.startswith('qemu-')
  except OSError:pass
lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T139',pid=os.getpid(),exclusive=True,output=str(OUT),previous_owner=old.get('previous_owner')),lock);lock.flush()
original={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in ORIGINAL.iterdir() if p.is_file()};(OUT/'original-hashes.json').write_text(json.dumps(original,indent=2))
cmd=json.loads((ORIGINAL/'command.json').read_text())['command'];binary=cmd[-1]
with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
cmd[cmd.index('-g')+1]=str(port)
(OUT/'qemu-command.json').write_text(json.dumps(cmd,indent=2))
event_lock=threading.Lock();events=[]
def pipe(proc,name):
 with (OUT/name).open('w') as f:
  for line in proc.stdout:
   f.write(line);f.flush()
   if any(x in line for x in ['E2_PROGRESS','SIGABRT','Breakpoint','T139','Aborted']):
    with event_lock:events.append(dict(time=time.monotonic(),stream=name,line=line.strip()));(OUT/'events.json').write_text(json.dumps(events,indent=2))
child=None;gdb=None
try:
 child=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True,cwd=OUT);qt=threading.Thread(target=pipe,args=(child,'qemu.log'));qt.start();time.sleep(.3)
 commands=['set pagination off','set confirm off','set print elements 32','handle SIGALRM nostop noprint pass','handle SIGPIPE nostop noprint pass','target remote 127.0.0.1:'+str(port),'break abort','continue','printf "T139_FIRST_ABORT_OR_STOP\\n"','bt 40','info registers','p lift_sync_depth','p lift_sync_stack','info threads','printf "T139_SELECTED_CAPTURE_COMPLETE\\n"','detach']
 gc=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q','-batch',binary,*[v for c in commands for v in ['-ex',c]]];(OUT/'gdb-command.json').write_text(json.dumps(gc,indent=2))
 gdb=subprocess.Popen(gc,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True);gt=threading.Thread(target=pipe,args=(gdb,'gdb.log'));gt.start()
 try:gdb.wait(timeout=180)
 except subprocess.TimeoutExpired:os.killpg(gdb.pid,signal.SIGKILL);gdb.wait()
 gt.join();(OUT/'gdb-result.json').write_text(json.dumps(dict(returncode=gdb.returncode)))
finally:
 for p in [gdb,child]:
  if p is not None and p.poll() is None:os.killpg(p.pid,signal.SIGKILL);p.wait()
 if child is not None:qt.join()
 assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in original.items())
 release=dict(owner=None,status='released',previous_owner='E1 T139',pid=None,exclusive=False,output=str(OUT));lock.seek(0);lock.truncate();json.dump(release,lock);lock.flush();os.fsync(lock.fileno());fcntl.flock(lock,fcntl.LOCK_UN);lock.close();(OUT/'reservation-release.json').write_text(json.dumps(release))
print((OUT/'gdb.log').read_text()[:13000],flush=True)
