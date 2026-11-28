#!/usr/bin/env python3
"""Run real Vulkan under QEMU; separate optional OOM experiment, not Horizon.
Stop via SIGINT/SIGTERM or --stop-file; SIGKILL fallback after 15 seconds.
"""
import argparse,fcntl,hashlib,json,os,platform,resource,signal,socket,subprocess,time
from resources import validate_resources
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'out/t285';LIMIT=9600000000
parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);parser.add_argument('--smoke',action='store_true');parser.add_argument('--wait-bank',action='store_true');parser.add_argument('--timeout',type=int,default=2400);parser.add_argument('--resources',type=Path,required=True)
parser.add_argument('--game',type=Path,required=True)
parser.add_argument('--mode',choices=['real','oom'],default='real')
parser.add_argument('--limit-bytes',type=int,default=LIMIT,help='OOM only: host virtual address limit incl. QEMU, guest and renderer; not Horizon')
parser.add_argument('--stop-file',type=Path)
parser.add_argument('--stop-after-present',action='store_true',help='Stop after the existing Vulkan readback confirms its first present')
parser.add_argument('--present-count',type=int,default=1,help='Completed readbacks required before optional present stop')
parser.add_argument('--pad-script',default=os.environ.get('ME1_PAD_SCRIPT','20-21:0x8+60-61:0x4000+100-101:0x4000'),help='Seconds from first guest pad read: start-end:mask separated by +')
args=parser.parse_args()
if args.timeout<=0:raise SystemExit('timeout must be positive')
from pad_script import validate_pad_script, pad_evidence
validate_pad_script(args.pad_script)
if args.present_count<1:raise SystemExit('present-count must be positive')
res=validate_resources(args.resources)
if not args.game.is_dir():raise SystemExit('GAME_DIRECTORY_MISSING')
# Accept the dump selected in the existing launcher, or its ME1 directory.
if (args.game/'ME1/BioGame').is_dir():args.game=args.game/'ME1'
if not (args.game/'BioGame').is_dir():raise SystemExit('ME1_BIOGAME_DIRECTORY_MISSING')
if args.mode=='oom' and args.limit_bytes<=0:raise SystemExit('OOM limit must be positive')
if os.environ.get('VC_MOCK','0')!='0' or os.environ.get('ME1_HOST_VC_MOCK','0')!='0':raise SystemExit('VC_MOCK prohibited')
LIMIT=args.limit_bytes if args.mode=='oom' else None

out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'jobdump').mkdir()
binary=res['binary'];sysroot=res['sysroot']
(out/'cache').mkdir()
assert not any((out/'cache').iterdir())
(out/'filelist.txt').write_bytes(res['filelist'].read_bytes())
try:(out/'assets').symlink_to(args.game.resolve(),target_is_directory=True)
except OSError as exc:
 raise SystemExit('OUTPUT_LINK_UNSUPPORTED: select a local NTFS results folder (for example your home folder); '+str(exc))
env=['ME1_T8_CACHE_DIR='+str(out/'cache'),'ME1_ENTRY=0x80','ME1_YIELD_QUOTA=4096','ME1_HLE_LIMIT=0','ME1_STOP_AT_PLACEHOLDER=0','ME1_HEAP_ALLOC=1','ME1_RENDER_STATS=1','ME1_FAST_HLE=1','ME1_FAST_TIER2=0','ME1_GUEST_IMAGE='+str(res['guest_image']),'ME1_NATIVE_THREADS=1','ME1_JOBDUMP=1','ME1_PAD_SCRIPT='+args.pad_script,'VK_DRIVER_FILES='+str(sysroot/'usr/share/vulkan/icd.d/lvp_icd.aarch64.json'),'VK_ICD_FILENAMES='+str(sysroot/'usr/share/vulkan/icd.d/lvp_icd.aarch64.json'),'LD_LIBRARY_PATH='+str(sysroot/'usr/lib/aarch64-linux-gnu')+':'+str(sysroot/'usr/lib/llvm-19/lib'),'LP_NUM_THREADS=4']
# Accommodate Mesa package naming while using an absolute local ICD manifest.
icds=list((sysroot/'usr/share/vulkan/icd.d').glob('*lvp*'));assert len(icds)==1,icds
env=[x.split('=',1)[0]+'='+str(icds[0]) if x.startswith(('VK_DRIVER_FILES=','VK_ICD_FILENAMES=')) else x for x in env]
if args.smoke:env.append('T285_SMOKE=1')
cmd=['qemu-aarch64-static','-cpu','neoverse-n2','-L',str(sysroot)]
for e in env:cmd+=['-E',e]
cmd.append(str(binary))
lock=open('/home/icasula/qemu-bank.lock','a+')
while True:
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
 except BlockingIOError:
  if not args.wait_bank:raise SystemExit('BANK_BUSY')
  print('WAIT_BANK',Path(lock.name).read_text(),flush=True);time.sleep(10)
other=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  exe=(p/'cmdline').read_bytes().split(b'\0')[0]
  if Path(os.fsdecode(exe)).name.startswith('qemu-'):other.append(int(p.name))
 except OSError:pass
if other:raise SystemExit('QEMU_RUNNING '+str(other))
previous=Path(lock.name).read_text().strip()
if previous and json.loads(previous).get('owner'):raise SystemExit('STALE_OR_ACTIVE_RESERVATION '+previous)
def write_lock(obj):
 lock.seek(0);lock.truncate();json.dump(obj,lock);lock.flush()
write_lock(dict(owner='E2 T721',pid=os.getpid(),exclusive=True,purpose=args.mode+' Vulkan '+('smoke' if args.smoke else 'runtime'),output=str(out)))
def limit_child():
 if LIMIT is not None:resource.setrlimit(resource.RLIMIT_AS,(LIMIT,LIMIT))
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def snapshot(label):
 data={'label':label,'elapsed':time.monotonic()-start,'pid':proc.pid}
 for name in ['status','limits','maps']:
  try:(out/(label+'-'+name)).write_bytes((Path('/proc')/str(proc.pid)/name).read_bytes())
  except OSError:pass
 with (out/'samples.jsonl').open('a') as f:f.write(json.dumps(data)+'\n')
def request_stop(signum,frame):
 args.stop_requested=True
args.stop_requested=False
signal.signal(signal.SIGTERM,request_stop)
signal.signal(signal.SIGINT,request_stop)
binary_hash=hashlib.file_digest(binary.open('rb'),'sha256').hexdigest()
start=time.monotonic();reason=None;proc=None;forced_kill=False
try:
 with (out/'qemu.log').open('wb') as log:
  proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=out,preexec_fn=limit_child,start_new_session=True,env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T257_','T267_','T285_','VC_MOCK','VK_','LD_'))})
  (out/'command.json').write_text(json.dumps(dict(command=cmd,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),resources_sha256=hashlib.sha256(args.resources.read_bytes()).hexdigest(),pid=proc.pid,host=platform.node(),limit_bytes=LIMIT,binary_sha256=binary_hash,mode=args.mode,resources=str(args.resources.resolve()),timeout_seconds=args.timeout,stop_file=str(args.stop_file) if args.stop_file else None,pad_script=args.pad_script,horizon_equivalent=False),indent=2))
  # Observe QEMU immediately after exec, without a debugger changing signal delivery.
  for _ in range(100):
   if proc.poll() is not None:break
   try:
    if (Path('/proc')/str(proc.pid)/'exe').resolve().name.startswith('qemu-'):
     snapshot('initial-qemu-after-exec');break
   except OSError:pass
   time.sleep(.001)
  pos=0;tail=b'';last=time.monotonic();seen=set();first_failure=None;readbacks=0
  while proc.poll() is None:
   time.sleep(.5);now=time.monotonic()
   with (out/'qemu.log').open('rb') as f:f.seek(pos);chunk=f.read()
   pos+=len(chunk);lines=(tail+chunk).split(b'\n');tail=lines.pop()
   for raw in lines:
    line=raw.decode(errors='replace')
    if line.startswith('T8B_NATIVE IMAGE=present-'):
     seen.add('READBACK_PRESENT');readbacks+=1
    # The loader reports advancing reads separately from render flips.
    if line.startswith(('RENDER_FLIP','HOST_HLE_CALL','T285_SUBMIT_OK','[fios] progress','[fios] read ')):last=now
    for tag in ['HOST_ARENA_MAP','T285_DEVICE','T285_SUBMIT_OK','T257_MARK','T267_POST_VIDEO','T257_DONE']:
     if tag in line and tag not in seen:seen.add(tag);snapshot(tag);print(line,flush=True)
    if ('T285_VK_ALLOC_END' in line and 'rc=0 ' not in line) or any(x in line for x in ['HOST_BLOCK_FAULT','Cannot allocate memory','failed to allocate','qemu: uncaught']):
     if first_failure is None:first_failure=line;snapshot('first-failure');(out/'first-failure.txt').write_text(line+'\n')
   if args.stop_after_present and readbacks>=args.present_count:reason='FIRST_PRESENT' if args.present_count==1 else 'PRESENT_TARGET';break
   if args.stop_requested or (args.stop_file and args.stop_file.exists()):reason='STOP_REQUESTED';break
   if now-start>args.timeout:reason='TIMEOUT';break
   if now-last>120:reason='STALL_120_SECONDS';snapshot('stall');break
  if proc.poll() is None:
   os.killpg(proc.pid,signal.SIGINT)
   try:proc.wait(timeout=15)
   except subprocess.TimeoutExpired:forced_kill=True;os.killpg(proc.pid,signal.SIGKILL);proc.wait()
  # Fast loader/QEMU failures can terminate between polls; inspect the final bytes too.
  final=(out/'qemu.log').read_text(errors='replace')
  for tag in ['HOST_ARENA_MAP','T285_DEVICE','T285_SUBMIT_OK','T257_MARK','T267_POST_VIDEO','T257_DONE']:
   if tag in final:seen.add(tag)
  if first_failure is None:
   for line in final.splitlines():
    if ('T285_VK_ALLOC_END' in line and 'rc=0 ' not in line) or any(t in line for t in ['HOST_BLOCK_FAULT','Cannot allocate memory','failed to allocate','qemu: uncaught','Could not open','error while loading shared libraries','std::bad_alloc','Could not reserve','Unable to allocate']):
     first_failure=line;(out/'first-failure.txt').write_text(line+'\n');break
  if first_failure is None and proc.returncode<0:first_failure='PROCESS_SIGNAL '+signal.Signals(-proc.returncode).name
  reason=reason or 'EXIT'
  (out/'pad-evidence.json').write_text(json.dumps(pad_evidence(final,args.pad_script),indent=2))
  (out/'result.json').write_text(json.dumps(dict(forced_kill=forced_kill,mode=args.mode,limit_bytes=LIMIT,horizon_equivalent=False,reason=reason,rc=proc.returncode,elapsed=time.monotonic()-start,first_failure=first_failure,completed_readbacks=len(list(out.glob('present-*.ppm'))),pad=pad_evidence(final,args.pad_script),markers=sorted(seen)),indent=2))
  print((out/'result.json').read_text(),flush=True)
finally:
 if proc and proc.poll() is None:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
 write_lock(dict(owner=None,status='released',previous_owner='E2 T721',exclusive=False,pid=None));fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
