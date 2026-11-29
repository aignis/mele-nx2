"""Sequential local 30->150 functional gates; no CPU performance assertion."""
from pathlib import Path
import os,json,subprocess,time,fcntl,signal,re,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1173/gate';d=json.loads((O/'build.json').read_text())
env=json.loads(Path('/mnt/c/Users/halco/AppData/Local/Temp/t937-20261129-080446/plan.json').read_text())['environment']
env['ME1_GUEST_IMAGE']='/home/icasula/e2-integration-me1/out/t579-qemu/bench/guest_image.bin'
env['ME1_GAME_ROOT']='/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1'
lock=open('/home/icasula/qemu-bank.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert subprocess.run(['pgrep','-af','^qemu-aarch64'],capture_output=True).returncode!=0
results=[]
for label in ['control','candidate']:
 case=O/(label+'-run');case.mkdir(exist_ok=False);binary=d['variants'][label]['binary'];cmd=['qemu-aarch64-static','-cpu','max']
 for k,v in env.items():cmd+=['-E',k+'='+v]
 cmd+=[binary];start=time.monotonic();reason='timeout';last=0
 with (case/'startup.log').open('w') as log:
  proc=subprocess.Popen(cmd,cwd=case,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   while proc.poll() is None and time.monotonic()-start<600:
    text=(case/'startup.log').read_text(errors='replace')
    if 'T899_CAPTURE_SEALED' in text:reason='sealed';break
    if any(x in text for x in ['T899_CAPTURE_REJECT','HOST_BLOCK_FAULT','HOST_CRASH','qemu: uncaught']):reason='fault';break
    if time.monotonic()-start-last>=45:
     print(label,'seconds',round(time.monotonic()-start),'progress',re.findall(r'T886_MAIN_PROGRESS[^\n]*',text)[-1:],flush=True);last=time.monotonic()-start
    time.sleep(.25)
   else:
    if proc.poll() is not None:reason='spontaneous_exit'
  finally:
   if proc.poll() is None:proc.terminate()
   try:rc=proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
 text=(case/'startup.log').read_text(errors='replace');boundaries=re.findall(r'T976_BOUNDARY tid=(\d+) pid=(\d+) lifetime=(\d+) flip=(30|150) ',text)
 journal=(case/'capture.journal').read_text() if (case/'capture.journal').exists() else ''
 passed=reason=='sealed' and len(boundaries)==2 and boundaries[0][:3]==boundaries[1][:3] and [x[3] for x in boundaries]==['30','150'] and '"type":"seal"' in journal
 item=dict(variant=label,status='PASS' if passed else 'FAIL',reason=reason,returncode=rc,elapsed_seconds=time.monotonic()-start,boundaries=boundaries,command=cmd,binary_sha256=d['variants'][label]['sha256'],log_sha256=hashlib.sha256((case/'startup.log').read_bytes()).hexdigest(),scope='local QEMU CPU-HLE, VC mock; no performance or physical claim')
 (case/'result.json').write_text(json.dumps(item,indent=2)+'\n');results.append(item);(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(label,item['status'],reason,flush=True)
 assert passed, str(case/'result.json')
