from pathlib import Path
import os,sys,json,subprocess,time,fcntl,signal,re
bank=Path('/home/icasula/e3-t130-bank');notice=bank/'e1-ready.txt';assert notice.exists(), 'E1 notice required before launch'
identity=json.loads((bank/'identity.json').read_text());assert not (bank/'pids.json').exists(),'already launched'
lock=(bank/'slot2.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
caps=bank/'captures';caps.mkdir(exist_ok=True);fifo=bank/'gdb-control.fifo';os.mkfifo(fifo);fd=os.open(fifo,os.O_RDWR);stdin=os.fdopen(fd,'r',buffering=1)
env={'ME1_ENTRY':'0x80','ME1_YIELD_QUOTA':'4096','ME1_HLE_LIMIT':'0','ME1_STOP_AT_PLACEHOLDER':'0','ME1_HEAP_ALLOC':'1','ME1_RENDER_STATS':'1','ME1_SAMPLE_MS':'1000','ME1_CROSS_PERIODIC':'0','ME1_FAST_HLE':'1','ME1_FAST_TIER2':'0','ME1_GUEST_IMAGE':identity['image'],'ME1_NATIVE_THREADS':'1','ME1_JOBDUMP':'1','ME1_JOBDUMP_DIR':str(caps),'ME1_JOBDUMP_FLIPS':'0'}
cpus=','.join(map(str,sorted(os.sched_getaffinity(0))[:6]));cmd=['nice','-n','10','taskset','-c',cpus,'qemu-aarch64-static','-cpu','max','-g',str(identity['port'])]
for k,v in env.items():cmd+=['-E',k+'='+v]
cmd+=[identity['binary']];(bank/'launch.json').write_text(json.dumps(dict(command=cmd,E1_notice=notice.read_text()),indent=2))
qlog=(bank/'qemu.log').open('w');glog=(bank/'gdb.log').open('w');child=subprocess.Popen(cmd,cwd=bank,stdout=qlog,stderr=subprocess.STDOUT,start_new_session=True)
gcmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q',identity['binary'],'-ex','set pagination off','-ex','set confirm off','-ex','handle SIGALRM nostop noprint pass','-ex','handle SIGPIPE nostop noprint pass','-ex','handle SIGINT stop print nopass','-ex','target remote 127.0.0.1:'+str(identity['port']),'-ex','printf "T130_GDB_READY\\n"','-ex','continue']
debugger=subprocess.Popen(gcmd,stdin=stdin,stdout=glog,stderr=subprocess.STDOUT,start_new_session=True);pids=dict(qemu=child.pid,gdb=debugger.pid,runner=os.getpid());(bank/'pids.json').write_text(json.dumps(pids));reservation=dict(task='T130',owner='E3',status='running',port=identity['port'],output=str(bank),exclusive=False,**pids);(bank/'reservation.json').write_text(json.dumps(reservation,indent=2));start=last=time.monotonic();prev='';reason=None
try:
 while child.poll() is None and time.monotonic()-start<3600:
  text=(bank/'qemu.log').read_text(errors='replace');progress='\n'.join(l for l in text.splitlines() if any(k in l for k in ['E2_STAT','RENDER_FLIP','flip=','blocks=','JOBDUMP','T130_PAD_DELIVER']))[-3000:]
  counters=re.findall(r'blocks=(\d+).*?flips=(\d+)',text)
  flips=re.findall(r'RENDER_FLIP id=(\d+)',text)
  key=(counters[-1] if counters else None,flips[-1] if flips else None)
  if key!=prev:prev=key;last=time.monotonic()
  (bank/'monitor.json').write_text(json.dumps(dict(elapsed=time.monotonic()-start,idle=time.monotonic()-last,qemu_alive=child.poll() is None,tail=progress[-800:])))
  if (bank/'stop').exists():reason='requested_stop';break
  if time.monotonic()-last>=120:reason='no_progress_120s';break
  time.sleep(2)
 if child.poll() is None:
  with fifo.open('w') as f:f.write('thread apply all bt 16\necho T130_STACK_END\\n\n')
  os.kill(debugger.pid,signal.SIGINT);deadline=time.monotonic()+30
  while time.monotonic()<deadline and 'T130_STACK_END' not in (bank/'gdb.log').read_text(errors='replace'):time.sleep(.2)
finally:
 for process in [child,debugger]:
  if process.poll() is None:os.killpg(process.pid,signal.SIGKILL);process.wait()
 reservation.update(status='released',reason=reason);(bank/'reservation.json').write_text(json.dumps(reservation,indent=2));fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
