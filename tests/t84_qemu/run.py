#!/usr/bin/env python3
"""Sequential seeded CPU/runtime gates; exclusive reservation, bounded stall, all-thread stacks."""
import argparse,csv,fcntl,hashlib,json,os,re,signal,socket,subprocess,time,statistics
from pathlib import Path
from protocol import Lines,Progress
import capture
ROOT=Path(__file__).resolve().parents[2];GDB='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb'
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--variant',default='09');p.add_argument('--seeds',default='101,202,303,404,505');p.add_argument('--cpus',default='0,1');p.add_argument('--budget',type=int,default=1400);p.add_argument('--stall',type=int,default=120);p.add_argument('--hang-at',type=int,default=0);p.add_argument('--native-threads',action='store_true');p.add_argument('--baseline',type=Path);p.add_argument('--retry-failed-result',type=Path);p.add_argument('--owner',default='E2 T84');p.add_argument('--fixture-only',action='store_true');p.add_argument('--first-flips',type=int,default=0,help='CPU/HLE smoke only; stop after this many flips, no IME claim');a=p.parse_args()
assert a.first_flips>=0 and not (a.first_flips and (a.baseline or a.hang_at or a.fixture_only))
assert a.stall==120,'T84 production watchdog is fixed at 120 seconds';seeds=[int(x,0) for x in a.seeds.split(',')];assert len(set(seeds))==len(seeds)
if not a.first_flips and not a.hang_at and not a.retry_failed_result and not a.fixture_only:assert len(seeds)>=5,'at least five seeds per variant'
retry=None
if a.retry_failed_result:
 retry=json.loads(a.retry_failed_result.read_text());assert retry['status']=='FAIL' and not retry['stacks_saved_before_termination'] and seeds==[retry['seed']],'RETRY_REQUIRES_ONE_ORIGINAL_CAPTURE_FAILURE'
a.out.mkdir(parents=True,exist_ok=False)
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def qemus():
 rows=[]
 for x in Path('/proc').iterdir():
  if not x.name.isdigit():continue
  try:cmd=(x/'cmdline').read_bytes().split(b'\0')[0]
  except OSError:continue
  if Path(os.fsdecode(cmd)).name.startswith('qemu-'):rows.append(int(x.name))
 return rows
cpus=[int(x) for x in a.cpus.split(',')];assert set(cpus)<=os.sched_getaffinity(0)
build=json.loads(a.build.read_text());assert a.fixture_only==bool(build.get('test_fixture',False)),'FIXTURE_SCOPE_MISMATCH';binary=Path(build['binary']);image=Path(build['image']);assert sha(binary)==build['binary_sha256'] and sha(image)==build['image_sha256']
if retry:
 assert retry['binary_sha256']==build['binary_sha256'],'RETRY_CANDIDATE_MISMATCH'
 save(a.out/'retry-of.json',dict(path=str(a.retry_failed_result),sha256=sha(a.retry_failed_result),original_status=retry['status'],original_result=retry,scope='Single affected seed diagnostic retry; not the five-seed battery; original FAIL immutable'))
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert not qemus(),'QEMU_BUSY'
lock.seek(0);lock.truncate();json.dump({'owner':a.owner,'exclusive':True,'pid':os.getpid(),'output':str(a.out),'seeds':seeds},lock);lock.flush();save(a.out/'reservation.json',{'owner':a.owner,'exclusive':True,'pid':os.getpid(),'lock':'/home/icasula/qemu-bank.lock','sequential':True,'initial_qemu_pids':qemus()})
results=[]
for seed in seeds:
 fiber_script=ROOT/('tests/t121_short_bank/native-only.gdb' if a.fixture_only else 'tests/t84_qemu/fibers.gdb')
 case=a.out/str(seed);case.mkdir();env={'ME1_ENTRY':'0x80','ME1_YIELD_QUOTA':'4096','ME1_HLE_LIMIT':'0','ME1_STOP_AT_PLACEHOLDER':'0','ME1_HEAP_ALLOC':'1','ME1_RENDER_STATS':'0','ME1_SAMPLE_MS':'1000','ME1_CROSS_PERIODIC':'1','ME1_FAST_HLE':'1','ME1_FAST_TIER2':'0','ME1_GUEST_IMAGE':str(image),'T84_SEED':str(seed),'T84_HANG_AT':str(a.hang_at)}
 if a.native_threads:env['ME1_NATIVE_THREADS']='1'
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 cmd=['taskset','-c',a.cpus,'qemu-aarch64-static','-cpu','max','-g',str(port)]
 for k,v in env.items():cmd+=['-E',k+'='+v]
 cmd+=[str(binary)];save(case/'command.json',{'variant':a.variant,'seed':seed,'binary_sha256':build['binary_sha256'],'reference_sha256':build['reference_sha256'],'image_sha256':build['image_sha256'],'command':cmd,'cpus':cpus,'watchdog_seconds':a.stall,'build_manifest_sha256':sha(a.build),'runner_sha256':sha(Path(__file__)),'protocol_sha256':sha(ROOT/'tests/t84_qemu/protocol.py'),'stack_script_sha256':sha(fiber_script),'capture_helper_sha256':sha(ROOT/'tests/t84_qemu/capture.py')})
 with (case/'qemu.log').open('w') as log,(case/'stacks.log').open('w') as stacks,(case/'cpu-threads.jsonl').open('w') as cpuout:
  child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,cwd=case);save(case/'pids.json',{'qemu':child.pid,'runner':os.getpid()});time.sleep(.3)
  dbgcmd=[GDB,'-q','-batch',str(binary),'-ex','set pagination off','-ex','set confirm off','-ex','set print elements 24','-ex','handle SIGALRM nostop noprint pass','-ex','handle SIGPIPE nostop noprint pass','-ex','handle SIGINT stop print nopass','-ex','target remote 127.0.0.1:'+str(port),'-ex','continue',*[item for command in capture.commands(fiber_script) for item in ['-ex',command]]];save(case/'debugger-command.json',dbgcmd)
  debugger=subprocess.Popen(dbgcmd,stdout=stacks,stderr=subprocess.STDOUT,start_new_session=True);start=time.monotonic();last_progress=start;watch=Progress(start);lines=Lines();offset=0;ime=None;reason=None;roles={};maxblocks=maxflips=0;conflicts=[];next_report=start+60
  try:
   while child.poll() is None:
    now=time.monotonic()
    with (case/'qemu.log').open(errors='replace') as f:f.seek(offset);chunk=f.read();offset=f.tell()
    text=lines.feed(chunk)
    for m in re.finditer(r'T84_ROLE tid=(\d+) role=(\w+) slot=(-?\d+) cpu=(-?\d+)',text):
     tid,role,slot,cpu=m.groups()
     if roles.get(int(tid),{}).get('role')!='guest' or role=='guest':roles[int(tid)]={'role':role,'slot':int(slot),'reported_cpu':int(cpu)}
    watch.feed(text,now);last_progress=watch.last;maxblocks=watch.blocks;maxflips=watch.flips
    if ime is None and re.search(r'E2_IME mono_us=\d+',text):ime=now-start;reason='IME'
    for task in (Path('/proc')/str(child.pid)/'task').glob('*'):
     try:
      st=(task/'stat').read_text().rsplit(')',1)[1].split();row={'elapsed':now-start,'tid':int(task.name),'host_cpu':int(st[36]),'user_ticks':int(st[11]),'system_ticks':int(st[12]),**roles.get(int(task.name),{'role':'qemu_internal_or_unattributed'})};cpuout.write(json.dumps(row)+'\n')
     except (OSError,ValueError,IndexError):pass
    cpuout.flush();conflicts=sorted(set(qemus())-{child.pid})
    if a.first_flips and maxflips>=a.first_flips and maxblocks>0:reason='FIRST_FLIPS'
    if conflicts:reason='QEMU_CONFLICT'
    if debugger.poll() is not None and reason is None:reason='DEBUGGER_STOP_OR_GUEST_CRASH'
    if now-last_progress>=a.stall:reason='STALL_120S'
    if now-start>=a.budget:reason='BUDGET'
    if reason:break
    if now>=next_report:
     print(json.dumps({'seed':seed,'variant':a.variant,'elapsed':round(now-start,1),'blocks':maxblocks,'flips':maxflips,'idle_seconds':round(now-last_progress,1)}),flush=True);next_report=now+60
    time.sleep(1)
   # A natural process exit can append IME between the last poll and EOF.
   tail=(case/'qemu.log').read_text(errors='replace')
   if ime is None and re.search(r'E2_IME mono_us=\d+',tail):
    ime=time.monotonic()-start
    if reason in [None,'PROCESS_EXIT','DEBUGGER_STOP_OR_GUEST_CRASH']:reason='IME'
   if reason is None:reason='PROCESS_EXIT'
   # Signal QEMU, not noninteractive GDB: user-mode QEMU reports this
   # stop to its connected debugger. GDB suppresses delivery to host_stop;
   # queued backtraces and fiber commands finish BEFORE termination.
   if reason=='STALL_120S':
    captured=capture.finish(debugger,child,stacks,case/'stacks.log')
   else:
    stacks.flush();os.fsync(stacks.fileno());end=time.monotonic();captured=dict(complete=False,capture_requested=False,reason='Criterion641: stacks required on120s stall, not normal IME',capture_start=end,capture_end=end,stacks_fsynced=True,captured_threads=[])
   save(case/'capture.json',captured)
   capture_start=captured['capture_start'];capture_end=captured['capture_end'];stack_ok=captured['complete']
   save(case/'pretermination.json',{'seed':seed,'reason':reason,'stacks_saved_before_termination':stack_ok,'gdb_rc':debugger.returncode,'capture_start':capture_start,'capture_end':capture_end,'qemu_still_alive':child.poll() is None,'stacks_fsynced':captured['stacks_fsynced'],'captured_threads':captured['captured_threads'],'guest_roles':roles,'last_progress_age':time.monotonic()-last_progress})
   terminated_at=time.monotonic();save(case/'termination-order.json',{'capture_fsync_finished':capture_end,'termination_signal_after':terminated_at,'complete_before_termination':stack_ok and capture_end<=terminated_at});controlled_kill=child.poll() is None
   # End an observed IME/stall without depending on the guest's SIGINT handler:
   # a detached QEMU gdbstub can retain its SIGINT pass mask. This intentional
   # SIGKILL is separately labeled and never classified as a guest crash.
   if controlled_kill:os.killpg(child.pid,signal.SIGKILL)
   rc=child.wait(timeout=10)
  finally:
   for proc in [debugger,child]:
    if proc.poll() is None:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
 text=(case/'qemu.log').read_text(errors='replace');errors={x:text.count(x) for x in ['UNMAPPED','BAD_FREE','STACK_CHK','HOST_BLOCK_FAULT','HOST_CRASH','WAIT_REG_MEM timeout','VC_MOCK_VIOLATION','Assertion','assertion failed','Segmentation fault','Aborted','qemu: uncaught target signal']};guest_roles={str(k):v for k,v in roles.items() if v['role']=='guest'}
 passed=(reason=='FIRST_FLIPS' if a.first_flips else reason=='IME') and ((controlled_kill and rc==-signal.SIGKILL) or rc==0) and (a.first_flips>0 or ime is not None) and not any(errors.values()) and not conflicts and bool(guest_roles)
 negative=a.hang_at>0 and reason=='STALL_120S' and stack_ok and 'T84_INJECTED_HANG' in text and capture_end<=terminated_at
 result={'variant':a.variant,'seed':seed,'status':'PASS' if passed else 'FAIL','injected_hang_control_pass':bool(negative),'ime_seconds':ime,'stop':reason,'seconds':time.monotonic()-start,'returncode':rc,'termination':'controlled_SIGKILL_after_capture' if controlled_kill else ('natural_exit' if rc==0 else 'unexpected_process_exit'),'flips':maxflips,'guest_blocks':maxblocks,'crashes':errors,'guest_thread_cpu_roles':guest_roles,'stacks_saved_before_termination':stack_ok,'conflicting_pids':conflicts,'binary_sha256':build['binary_sha256'],'log_sha256':sha(case/'qemu.log'),'stacks_sha256':sha(case/'stacks.log'),'cpu_samples_sha256':sha(case/'cpu-threads.jsonl'),'perturbations':len(re.findall(r'T84_PERTURB ',text))};save(case/'result.json',result);results.append(result);save(a.out/'results.json',results);print(json.dumps(result),flush=True)
 # Stop at a failure; preserve its seed, stacks and progress evidence for diagnosis.
 if not passed and not negative:break
summary={'cpus':cpus,'binary_sha256':build['binary_sha256'],'image_sha256':build['image_sha256'],'native_threads':a.native_threads,'variant':a.variant,'status':'PASS' if len(results)==len(seeds) and all(x['status']=='PASS' for x in results) else ('NEGATIVE_CONTROL_PASS' if a.hang_at and all(x['injected_hang_control_pass'] for x in results) else 'FAIL'),'planned_seeds':seeds,'completed':len(results),'ime_passes':sum(x['stop']=='IME' and x['status']=='PASS' for x in results),'first_flip_passes':sum(x['stop']=='FIRST_FLIPS' and x['status']=='PASS' for x in results),'smoke_only':bool(a.first_flips),'results':results,'diagnostic_retry':bool(retry),'test_fixture':a.fixture_only,'scope':'AArch64 CPU/runtime + VC mock, real 466-object guest; not renderer/NVK/Horizon affinity or menu FPS.'}
if a.baseline:
 base=json.loads(a.baseline.read_text());assert base['variant']=='09' and base['status']=='PASS' and base['ime_passes']>=5;assert base['cpus']==cpus and base['image_sha256']==build['image_sha256'];assert set(base['planned_seeds'])==set(seeds);byseed={x['seed']:x for x in base['results']};summary['comparison_to_09']=[{'seed':x['seed'],'ime_delta_seconds':x['ime_seconds']-byseed[x['seed']]['ime_seconds'] if x['ime_seconds'] is not None and byseed[x['seed']]['ime_seconds'] is not None else None,'flip_delta':x['flips']-byseed[x['seed']]['flips'],'crash_delta':{k:x['crashes'][k]-byseed[x['seed']]['crashes'].get(k,0) for k in x['crashes']},'status':x['status'],'baseline_status':byseed[x['seed']]['status']} for x in results]
if a.fixture_only:summary['scope']='Synthetic33-thread protocol fixture: no game IME, renderer,NVK or Horizon claim'
save(a.out/'summary.json',summary);print('BATCH',summary['status'],flush=True);raise SystemExit(0 if summary['status'] in ['PASS','NEGATIVE_CONTROL_PASS'] else 1)
