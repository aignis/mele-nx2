#!/usr/bin/env python3
from pathlib import Path
import argparse,json,hashlib,fcntl,os,subprocess,time,signal,socket,re,importlib.util
root=Path(__file__).resolve().parents[2];d=root/'tests/t98_asc_aarch64';p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--budget',type=int,default=1400);p.add_argument('--cpus',default='0,1');a=p.parse_args();a.out.mkdir(exist_ok=False)
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock.seek(0);previous=json.load(lock)
assert previous.get('status')=='released' or previous.get('owner') in [None,'E1 T98'],'RESERVATION_NOT_RELEASED'
def qemus():
 found=[]
 for f in Path('/proc').glob('[0-9]*/cmdline'):
  try:cmd=f.read_bytes().split(b'\0')[0]
  except OSError:continue
  if Path(os.fsdecode(cmd)).name.startswith('qemu-'):found.append(int(f.parent.name))
 return found
assert not qemus(),'QEMU_BUSY'
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def reservation(status):
 lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T98' if status!='released' else None,status=status,pid=os.getpid() if status!='released' else None,previous_owner='E1 T98' if status=='released' else previous.get('previous_owner'),output=str(a.out)),lock);lock.flush();os.fsync(lock.fileno())
reservation('reserved');save(a.out/'reservation-before.json',previous)
spec=importlib.util.spec_from_file_location('protocol','/home/icasula/e2-integration-09-b5-2c0-oom/tests/t84_qemu/protocol.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
GDB='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb';fibers='/home/icasula/e2-integration-09-b5-2c0-oom/tests/t84_qemu/fibers.gdb';results=[]
try:
 with (a.out/'build-stream.log').open('w') as stream:
  child=subprocess.Popen(['python3','-B',str(d/'build.py'),str(a.out/'build')],stdout=stream,stderr=subprocess.STDOUT)
  while child.poll() is None:time.sleep(1)
  assert child.returncode==0,'BUILD_FAILED: '+str(a.out/'build-stream.log')
 build=json.loads((a.out/'build/build.json').read_text());reservation('running')
 for variant in ['baseline','routed']:
  case=a.out/variant;case.mkdir();binary=build['binaries'][variant]['path'];env={'ME1_ENTRY':'0x80','ME1_YIELD_QUOTA':'4096','ME1_HLE_LIMIT':'0','ME1_STOP_AT_PLACEHOLDER':'0','ME1_HEAP_ALLOC':'1','ME1_RENDER_STATS':'0','ME1_SAMPLE_MS':'1000','ME1_CROSS_PERIODIC':'1','ME1_FAST_HLE':'1','ME1_FAST_TIER2':'0','ME1_GUEST_IMAGE':build['image']}
  if variant=='routed':env['T98_ASC_ACTIVE']='1'
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  cmd=['taskset','-c',a.cpus,'qemu-aarch64-static','-cpu','max','-g',str(port)]
  for k,v in env.items():cmd+=['-E',k+'='+v]
  cmd+=[binary];save(case/'command.json',dict(command=cmd,variant=variant,synthetic_submits=0,scope=build['scope']))
  assert not qemus(),'QEMU_CONFLICT'
  with (case/'qemu.log').open('w') as stream,(case/'stacks.log').open('w') as stacks:
   child=subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT,cwd=case,start_new_session=True)
   debugger_cmd=[GDB,'-q','-batch',binary,'-ex','set pagination off','-ex','set confirm off','-ex','handle SIGALRM nostop noprint pass','-ex','handle SIGINT stop print nopass','-ex','target remote 127.0.0.1:'+str(port),'-ex','continue','-ex','info threads','-ex','thread apply all bt full 48','-ex','p t98_map_guest_rax','-ex','p t98_map_guest_returns','-ex','source '+fibers,'-ex','detach'];save(case/'debugger-command.json',debugger_cmd);debugger=subprocess.Popen(debugger_cmd,stdout=stacks,stderr=subprocess.STDOUT,start_new_session=True);save(case/'pids.json',dict(qemu=child.pid,debugger=debugger.pid,runner=os.getpid()))
   start=time.monotonic();next_report=start+30;offset=0;lines=module.Lines();watch=module.Progress(start);reason=None
   try:
    while child.poll() is None:
     now=time.monotonic()
     with (case/'qemu.log').open(errors='replace') as f:f.seek(offset);chunk=f.read();offset=f.tell()
     text=lines.feed(chunk);watch.feed(text,now)
     if variant=='baseline' and 'T98_GAME_RETURN' in text:reason='BASELINE_MAP_RETURN_OBSERVED'
     if re.search(r'E2_IME mono_us=',text):reason='IME'
     if watch.stalled(now):reason='STALL_120S'
     if now-start>=a.budget:reason='BUDGET'
     if debugger.poll() is not None and reason is None:reason='DEBUGGER_STOP_OR_GUEST_CRASH'
     if reason:break
     if now>=next_report:print(json.dumps(dict(variant=variant,elapsed=round(now-start,1),blocks=watch.blocks,flips=watch.flips,idle_seconds=round(now-watch.last,1))),flush=True);next_report=now+30
     time.sleep(1)
    if reason is None:reason='PROCESS_EXIT'
    if child.poll() is None and debugger.poll() is None:os.kill(child.pid,signal.SIGINT)
    try:debugger.wait(timeout=25)
    except subprocess.TimeoutExpired:os.killpg(debugger.pid,signal.SIGKILL);debugger.wait()
    capture_before_kill=child.poll() is None
    if child.poll() is None:os.killpg(child.pid,signal.SIGKILL)
    rc=child.wait(timeout=10)
   finally:
    for proc in [debugger,child]:
     if proc.poll() is None:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
  text=(case/'qemu.log').read_text(errors='replace');stack=(case/'stacks.log').read_text(errors='replace');events=[l for l in text.splitlines() if l.startswith('T98_')];(case/'events.log').write_text('\n'.join(events)+'\n');maps=[l for l in events if l.startswith('T98_MAP_ENTER')];returns=[l for l in events if l.startswith('T98_MAP_FRAME_RETURN')];game_returns=[l for l in events if l.startswith('T98_GAME_RETURN')];dings=[l for l in events if l.startswith('T98_DING_ENTER')];failures=[l for l in text.splitlines() if any(x in l for x in ['T98_PROBE_FAIL','HOST_BLOCK_FAULT','HOST_CRASH','VC_MOCK_VIOLATION','qemu: uncaught target signal'])]
  result=dict(variant=variant,stop=reason,seconds=time.monotonic()-start,returncode=rc,blocks=watch.blocks,flips=watch.flips,map_events=maps,map_frame_returns=returns,game_register_returns=game_returns,dingdong_events=dings,game_dingdong_count=len(dings),synthetic_submits=0,backend_gfx='VC_MOCK',backend_compute='VC_MOCK_ASC_DIAGNOSTIC' if variant=='routed' else 'UNHANDLED_ORIGINAL',gpu=False,asc_cp_execution=False,stacks_before_kill=capture_before_kill and debugger.returncode==0 and 'T84_STACK_CAPTURE_COMPLETE' in stack,failures=failures)
  expected_ret='guest_rax=1' if variant=='routed' else 'guest_rax=0';result['map_abi_observed']=bool(maps and returns and any(expected_ret in line for line in game_returns) and not failures)
  save(case/'result.json',result);results.append(result);save(a.out/'results.json',results);print(json.dumps(result),flush=True)
  if not result['map_abi_observed']:break
 save(a.out/'summary.json',dict(results=results,scope=build['scope'],no_synthetic_submits=True,not_a_renderer_or_multicore_performance_validation=True))
finally:
 reservation('released');fcntl.flock(lock,fcntl.LOCK_UN);lock.close();print('T98_RESERVATION_RELEASED',flush=True)
