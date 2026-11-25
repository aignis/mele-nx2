from pathlib import Path
import os,sys,json,subprocess,time,fcntl,signal,re
bank=Path(os.environ.get('T130_BANK','/home/icasula/e3-t130-bank'));identity=json.loads((bank/'identity.json').read_text());assert not (bank/'pids.json').exists()
notice=Path('/home/icasula/e1-t126-validation/five-seeds/reservation-release.json');assert json.loads(notice.read_text())['status']=='released'
lock=Path('/home/icasula/qemu-bank.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
caps=bank/'captures';caps.mkdir(exist_ok=True);control=bank/'control';control.mkdir(exist_ok=True)
env={'ME1_ENTRY':'0x80','ME1_YIELD_QUOTA':'4096','ME1_HLE_LIMIT':'0','ME1_STOP_AT_PLACEHOLDER':'0','ME1_HEAP_ALLOC':'1','ME1_RENDER_STATS':'1','ME1_SAMPLE_MS':'1000','ME1_CROSS_PERIODIC':'0','ME1_FAST_HLE':'1','ME1_FAST_TIER2':'0','ME1_GUEST_IMAGE':identity['image'],'ME1_NATIVE_THREADS':'1','ME1_JOBDUMP':'1','ME1_JOBDUMP_DIR':str(caps),'ME1_JOBDUMP_FLIPS':'0','ME1_JOBDUMP_PADEDGE':'3','T130_CONTROL_ROOT':str(control)}
cpus=','.join(map(str,sorted(os.sched_getaffinity(0))[:6]));cmd=['nice','-n','10','taskset','-c',cpus,'qemu-aarch64-static','-cpu','max','-g',str(identity['port'])]
for k,v in env.items():cmd+=['-E',k+'='+v]
cmd+=[identity['binary']];(bank/'launch.json').write_text(json.dumps(dict(command=cmd,E1_notice=notice.read_text(),control='file requests; no interactive debugger stop/resume'),indent=2))
qlog=(bank/'qemu.log').open('wb');glog=(bank/'gdb.log').open('wb');child=subprocess.Popen(cmd,cwd=bank,stdout=qlog,stderr=subprocess.STDOUT,start_new_session=True)
gcmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q','-batch',identity['binary'],'-ex','set pagination off','-ex','set confirm off','-ex','handle SIGALRM nostop noprint pass','-ex','handle SIGPIPE nostop noprint pass','-ex','handle SIGINT stop print nopass','-ex','target remote 127.0.0.1:'+str(identity['port']),'-ex','continue','-ex','thread apply all bt','-ex','echo T130_STACK_END\\n']
debugger=subprocess.Popen(gcmd,stdout=glog,stderr=subprocess.STDOUT,start_new_session=True);pids=dict(qemu=child.pid,gdb=debugger.pid,runner=os.getpid());(bank/'pids.json').write_text(json.dumps(pids));reservation=dict(task='T130/T136',owner='E3',status='running',port=identity['port'],output=str(bank),exclusive=False,**pids)
def save():
 (bank/'reservation.json').write_text(json.dumps(reservation,indent=2));lock.seek(0);lock.truncate();json.dump(reservation,lock);lock.flush()
save();start=last=time.monotonic();offset=0;carry='';prev=None;reason=None
try:
 while child.poll() is None:
  now=time.monotonic()
  with (bank/'qemu.log').open('rb') as f:f.seek(offset);chunk=f.read();offset=f.tell()
  carry=(carry+chunk.decode(errors='replace'))[-10000:];pairs=re.findall(r'blocks=(\d+).*?flips=(\d+)',carry);flips=re.findall(r'RENDER_FLIP id=(\d+)',carry);key=(pairs[-1] if pairs else None,flips[-1] if flips else None)
  if key!=prev:prev=key;last=now
  (bank/'monitor.json').write_text(json.dumps(dict(elapsed=now-start,idle=now-last,progress=prev,qemu_alive=True,tail=carry[-800:])))
  if debugger.poll() is not None:reason='debugger_stop_or_guest_exit';break
  if (bank/'stop').exists():reason='requested_stop';break
  if now-last>120:reason='no_progress_120s';break
  if now-start>3600:reason='budget';break
  time.sleep(.5)
 if child.poll() is None and debugger.poll() is None:
  os.kill(child.pid,signal.SIGINT);deadline=time.monotonic()+30
  while time.monotonic()<deadline and debugger.poll() is None:time.sleep(.2)
finally:
 if child.poll() is None:os.killpg(child.pid,signal.SIGKILL);child.wait()
 if debugger.poll() is None:os.killpg(debugger.pid,signal.SIGKILL);debugger.wait()
 glog.close();qlog.close();reservation.update(status='released',reason=reason,returncode=child.returncode);save();lock.seek(0);lock.truncate();json.dump(dict(owner=None,status='released',previous_owner='E3 T130',pid=None,exclusive=False,output=str(bank)),lock);lock.flush();fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
