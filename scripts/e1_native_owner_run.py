#!/usr/bin/env python3
"""One bounded Step3b diagnostic run. Requires an ELF built with LIFT_WAIT_GRAPH.
The guest monitor emits one per-domain graph and exits on 30s without completed
flips, or its budget (both configurable; defaults 30s stall). This driver supplies
an independent hard watchdog (default budget+4s, at most 1210s).
"""
from pathlib import Path
import argparse,subprocess,os,time,signal,json,re,hashlib
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--binary',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cpu',type=int,default=0);p.add_argument('--seconds',type=int,default=175)
for name,default in [('owner-word','0x2675e20'),('owner-depth','0x2675e28'),('stack-lo','0x2f00000'),('stack-hi','0x9000000'),('code-lo','0x80'),('code-hi','0x1d00000')]:p.add_argument('--'+name,default=default)
p.add_argument('--stall-seconds',type=int);p.add_argument('--no-owner-probe',action='store_true',help='clean gate ELF without LIFT_OWNER_PROBE');p.add_argument('--watchdog-seconds',type=int)
p.add_argument('--audio-backpressure',choices=['0','1']);p.add_argument('--ring-base');p.add_argument('--ring-channels');p.add_argument('--callback-return');p.add_argument('--threshold-back')
a=p.parse_args()
if not 30<=a.seconds<=1200:p.error('budget must be 30..1200 seconds')
if a.stall_seconds is not None and not 1<=a.stall_seconds<=1200:p.error('stall must be 1..1200 seconds')
watchdog=a.seconds+4 if a.watchdog_seconds is None else a.watchdog_seconds
if not a.seconds<watchdog<=1210:p.error('watchdog must be > budget and <= 1210 seconds')
if a.cpu not in os.sched_getaffinity(0):p.error('CPU not available')
def qemu_pids():
 # Full argv0 from /proc/<pid>/cmdline (ps comm is truncated to 15 chars); any qemu-* binary counts.
 found=set()
 for d in os.listdir('/proc'):
  if not d.isdigit():continue
  try:argv=open('/proc/'+d+'/cmdline','rb').read().split(b'\0')
  except OSError:continue
  if argv and os.path.basename(argv[0].decode(errors='replace')).startswith('qemu-'):found.add(int(d))
 return found
if qemu_pids():raise SystemExit('QEMU_BUSY: do not overlap game runs')
defined=subprocess.check_output(['aarch64-linux-gnu-nm','--defined-only',str(a.binary.resolve())],text=True)
required=['lift_wg_start','lift_wg_enter','lift_wg_wait','me1_wg_dump_threads','me1_wg_dump_hle']
for name in required:
 if not re.search(r' [TW] '+name+r'$',defined,re.M):raise SystemExit('DIAGNOSTIC_INCOMPLETE missing defined '+name)
sink_present=bool(re.search(r' [TW] me1_host_audio_call$',defined,re.M))
if sink_present and a.audio_backpressure is None:raise SystemExit('EXPLICIT_SINK_BACKPRESSURE_MODE_REQUIRED')
if a.audio_backpressure is not None and not re.search(r' [TW] me1_host_audio_call$',defined,re.M):raise SystemExit('SAME_SINK_MODE_NOT_LINKED')
if a.audio_backpressure is not None and not re.search(r' [Bb] lift_sync_depth$',defined,re.M):raise SystemExit('RUNTIME_LOCK_CHECKS_NOT_LINKED')
probe_linked=bool(re.search(r' [bB] owner_cfg$',defined,re.M))
if a.no_owner_probe:
 if probe_linked:raise SystemExit('OWNER_PROBE_LINKED_IN_CLEAN_GATE')
 if any(x is not None for x in (a.ring_base,a.ring_channels,a.callback_return,a.threshold_back)):p.error('owner options need the probe')
elif not probe_linked: raise SystemExit('OWNER_PROBE_NOT_LINKED')
out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
env=dict(ME1_NATIVE_THREADS='1',ME1_ENTRY='0x80',ME1_YIELD_QUOTA='4096',ME1_HLE_LIMIT='0',ME1_STOP_AT_PLACEHOLDER='0',ME1_HEAP_ALLOC='1',ME1_RENDER_STATS='0',ME1_SAMPLE_MS='1000',ME1_TSAMPLE_EVERY='1',ME1_CROSS_PERIODIC='1',ME1_FAST_HLE='1',ME1_FAST_TIER2='0',ME1_GUEST_IMAGE=str(a.image.resolve()),ME1_WAIT_GRAPH_SECONDS=str(a.seconds))
if not a.no_owner_probe:env.update(ME1_OWNER_WORD=a.owner_word,ME1_OWNER_DEPTH=a.owner_depth,ME1_OWNER_STACK_LO=a.stack_lo,ME1_OWNER_STACK_HI=a.stack_hi,ME1_OWNER_CODE_LO=a.code_lo,ME1_OWNER_CODE_HI=a.code_hi)
if a.ring_base is not None:env['ME1_OWNER_RING_BASE']=a.ring_base
if a.ring_channels is not None:env['ME1_OWNER_RING_CHANNELS']=a.ring_channels
if a.callback_return is not None:env['ME1_OWNER_CALLBACK_RETURN']=a.callback_return
if a.threshold_back is not None:env['ME1_OWNER_THRESHOLD_BACK']=a.threshold_back
if a.audio_backpressure is not None:env['ME1_HOST_AUDIO_BACKPRESSURE']=a.audio_backpressure
if a.stall_seconds is not None:env['ME1_WAIT_GRAPH_STALL_SECONDS']=str(a.stall_seconds)
cmd=['taskset','-c',str(a.cpu),'qemu-aarch64-static','-cpu','max']
for k,v in env.items():cmd+=['-E',k+'='+v]
cmd+=[str(a.binary.resolve())]
manifest={'command':cmd,'binary':str(a.binary.resolve()),'binary_sha256':hashlib.sha256(a.binary.read_bytes()).hexdigest(),'image_sha256':hashlib.sha256(a.image.read_bytes()).hexdigest(),'cpu':a.cpu,'budget_seconds':a.seconds,'hard_watchdog_seconds':watchdog,'stall_seconds':30 if a.stall_seconds is None else a.stall_seconds}
(out/'command.json').write_text(json.dumps(manifest,indent=2)+'\n')
start=time.monotonic();conflict=[];forced=False
with (out/'qemu.log').open('w') as log:
 proc=subprocess.Popen(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 while proc.poll() is None:
  other=qemu_pids()-{proc.pid}
  if other or time.monotonic()-start>=watchdog:
   conflict=sorted(other);forced=True;os.killpg(proc.pid,signal.SIGKILL);break
  time.sleep(.25)
 rc=proc.wait()
elapsed=time.monotonic()-start;text=(out/'qemu.log').read_text(errors='replace')
flips=[dict(phase=phase,mono_ns=int(ns),elapsed_s=float(t),flip=int(f),index=int(i),slot=int(s)) for phase,ns,t,f,i,s in re.findall(r'WG_FLIP phase=(\w+) mono_ns=(\d+) elapsed_s=([\d.]+) flip=(\d+) index=(-?\d+) slot=(-?\d+)',text)]
progress=[dict(mono_ns=int(ns),blocks=int(b),flips=int(f),fast=int(h)) for ns,b,f,h in re.findall(r'E2_PROGRESS mono_ns=(\d+) blocks=(\d+) flips=(\d+) fast=(\d+)',text)]
reason=re.findall(r'WG_BEGIN reason=(\w+) elapsed_s=([\d.]+) flips=(\d+) submits=(\d+) since_flip_s=([\d.-]+)',text)
graph='\n'.join(l for l in text.splitlines() if l.startswith(('WG_BEGIN','WG_THREAD ','WG_STATE','WG_SEMA','WG_MUTEX','WG_COND','WG_EVF','WG_DOMAIN','WG_GUEST_POLL','WG_END')))+'\n'
(out/'wait-graph.log').write_text(graph)
errors={term:text.count(term) for term in ['UNMAPPED','BAD_FREE','STACK_CHK','HOST_BLOCK_FAULT','HOST_CRASH','WAIT_REG_MEM timeout','VC_MOCK_VIOLATION','LIFT_NATIVE_NO_ENTRY']}
result=dict(manifest,returncode=rc,elapsed_seconds=elapsed,forced_kill=forced,conflicting_pids=conflict,graph_count=len(reason),graph_complete='WG_END' in graph,owner_config_valid='OWNER_CONFIG enabled=1' in text,ring_config_valid='OWNER_RING_CONFIG enabled=1' in text,callback_config_valid='OWNER_CALLBACK_CONFIG enabled=1' in text,owner_memory_samples=text.count('OWNER_MEMORY '),stop=reason,flips=flips,progress=progress,errors=errors,native_workers=text.count('LIFT_NATIVE_START slot='),log_sha256=hashlib.sha256((out/'qemu.log').read_bytes()).hexdigest())
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['returncode','elapsed_seconds','forced_kill','conflicting_pids','graph_count','graph_complete','stop','native_workers','errors']},indent=2))
raise SystemExit(0 if not forced and not conflict and len(reason)==1 and result['graph_complete'] and not any(errors.values()) and ('OWNER_RING_CONFIG enabled=1' in text if a.ring_base is not None else True) and ('OWNER_CALLBACK_CONFIG enabled=1' in text if a.callback_return is not None else True) else 1)
