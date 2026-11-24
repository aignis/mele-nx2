#!/usr/bin/env python3
"""Bounded native-on-09 boot gate; reuses the accepted 09 corpus/bench input.
One or two host CPUs for a PC diagnostic. Neither closes the guest memory-order
prerequisites for activating multiple Horizon guest cores.
"""
import argparse,hashlib,json,os,re,shutil,signal,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--binary',type=Path,required=True);p.add_argument('--image',type=Path,required=True)
p.add_argument('--output',type=Path,required=True);p.add_argument('--seconds',type=int,default=1800)
p.add_argument('--cpu',type=int,default=min(os.sched_getaffinity(0)))
p.add_argument('--cores',type=int,choices=(1,2),default=1)
a=p.parse_args()
if a.cpu not in os.sched_getaffinity(0):p.error('CPU is outside the process allowed set')
selected=[c for c in sorted(os.sched_getaffinity(0)) if c>=a.cpu][:a.cores]
if len(selected)!=a.cores:p.error('Not enough allowed CPUs starting at --cpu')
if not 30<=a.seconds<=2400:p.error('budget must be 30..2400 seconds')
def qemu_pids():
    result=set()
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():continue
        try:arg=(entry/'cmdline').read_bytes().split(b'\0')[0]
        except OSError:continue
        if os.path.basename(arg).startswith(b'qemu-'):result.add(int(entry.name))
    return result
if qemu_pids():raise SystemExit('QEMU_BUSY; do not overlap game gates')
o=a.output.resolve();o.mkdir(parents=True,exist_ok=False)
image=o/'guest_image.bin';shutil.copyfile(a.image,image)
env=dict(ME1_NATIVE_THREADS='1',ME1_HOST_AUDIO_BACKPRESSURE='1',ME1_ENTRY='0x80',ME1_YIELD_QUOTA='4096',ME1_HLE_LIMIT='0',ME1_STOP_AT_PLACEHOLDER='0',ME1_HEAP_ALLOC='1',ME1_RENDER_STATS='0',ME1_SAMPLE_MS='1000',ME1_CROSS_PERIODIC='1',ME1_FAST_HLE='1',ME1_FAST_TIER2='0',ME1_GUEST_IMAGE=str(image))
cmd=['taskset','-c',','.join(map(str,selected)),'qemu-aarch64-static','-cpu','max']
for key,value in env.items():cmd+=['-E',key+'='+value]
cmd+=[str(a.binary.resolve())]
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
manifest=dict(command=cmd,binary_sha256=sha(a.binary),image_sha256=sha(image),cpus=selected,cores=a.cores,budget_seconds=a.seconds,scope='CPU/runtime boot with real 466-object guest corpus, synchronous VC mock, paced silent audio; not NVK/Horizon or menu FPS')
(o/'command.json').write_text(json.dumps(manifest,indent=2)+'\n')
start=time.monotonic();ime=None;complete=False;reason=None;conflicts=[];offset=0;tail='';next_report=start+60;stopping=None
with (o/'qemu.log').open('w') as log:
    child=subprocess.Popen(cmd,cwd=o,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    (o/'pid').write_text(str(child.pid)+'\n')
    while child.poll() is None:
        now=time.monotonic()
        with (o/'qemu.log').open(errors='replace') as f:f.seek(offset);chunk=f.read();offset=f.tell()
        text=tail+chunk
        if ime is None and re.search(r'E2_IME mono_us=\d+',text):ime=now-start;print('IME_OPEN',round(ime,3),flush=True)
        if re.search(r'IME_NAME first_flip=\d+ endstatus=0',text):complete=True
        tail=text[-2000:]
        other=qemu_pids()-{child.pid}
        if other:conflicts=sorted(other);reason='QEMU_CONFLICT'
        elif complete:reason='IME_COMPLETE'
        elif now-start>=a.seconds:reason='BUDGET'
        if reason and stopping is None:os.killpg(child.pid,signal.SIGINT);stopping=now
        if stopping is not None and now-stopping>10:os.killpg(child.pid,signal.SIGKILL);reason='FORCED_KILL';break
        if now>=next_report:
            progress=re.findall(r'E2_PROGRESS .*',text)
            print('PROGRESS',round(now-start,1),progress[-1] if progress else 'running',flush=True);next_report=now+60
        time.sleep(.5)
    rc=child.wait()
text=(o/'qemu.log').read_text(errors='replace')
errors={term:text.count(term) for term in ['UNMAPPED','BAD_FREE','STACK_CHK','HOST_BLOCK_FAULT','HOST_CRASH','WAIT_REG_MEM timeout','VC_MOCK_VIOLATION','LIFT_NATIVE_NO_ENTRY','Assertion','assertion failed']}
workers=len(re.findall(r'LIFT_NATIVE_START slot=',text));cross=len(re.findall(r'PAD_PERIODIC .*mask=0x4000',text))
passed=rc==124 and complete and ime is not None and not any(errors.values()) and not conflicts and workers>=2 and cross>0 and reason=='IME_COMPLETE'
result=dict(manifest,status='PASS' if passed else 'FAIL',returncode=rc,stop=reason,elapsed_seconds=time.monotonic()-start,ime_seconds=ime,ime_complete=complete,native_launches=workers,cross_presses=cross,errors=errors,conflicting_pids=conflicts,log_sha256=sha(o/'qemu.log'))
(o/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)
raise SystemExit(0 if passed else 1)
