
import sys,os,json,subprocess,time,signal,hashlib,re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import reserve,space
def conflicts():
 rows=[]
 for p in Path('/proc').iterdir():
  try:
   exe=Path(os.fsdecode((p/'cmdline').read_bytes().split(bytes([0]))[0])).name
   if exe.startswith('qemu-') or exe in ['cc1','cc1plus','aarch64-linux-gnu-gcc','ninja','make']:rows.append(int(p.name))
  except (OSError,ValueError):pass
 return rows
out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'out/t907';out.mkdir(parents=True,exist_ok=True); bank=reserve();space()
build=out/'build'
if not (build/'build.json').exists():
 subprocess.run([sys.executable,str(ROOT/'tests/t907/build.py'),str(build)],check=True)
space()
b=json.loads((build/'build.json').read_text())
assert hashlib.sha256(Path(b['binary']).read_bytes()).hexdigest()==b['binary_sha256']
orig=json.loads(Path('/home/icasula/e2-t80b-nro/out/t80b/qemu-full/101/command.json').read_text())['command']
cmd=[];i=0
while i<len(orig)-1:
 if orig[i]=='-g' or orig[i]=='-E' and orig[i+1].startswith('ME1_SAMPLE_MS='):i+=2;continue
 cmd.append(orig[i]);i+=1
streams=out/'streams'
results=[]
for mode in ['record','replay']:
 case=out/mode;case.mkdir()
 command=cmd+['-E','T899_CAPTURE=1','-E','T907_MODE='+mode,'-E','T911_OBSERVE=1','-E','T907_DIR='+str(streams),b['binary']]
 (case/'command.json').write_text(json.dumps(command,indent=2))
 env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}
 preflight=conflicts();(case/'preflight.json').write_text(json.dumps(preflight));assert not preflight,preflight
 start=time.monotonic();stop=None
 with (case/'qemu.log').open('w') as log:
  child=subprocess.Popen(command,cwd=case,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   while child.poll() is None:
    text=(case/'qemu.log').read_text(errors='replace')
    if 'T907_REJECT' in text:stop='TIME_FIRST_DISCREPANCY';break
    if 'T899_CAPTURE_REJECT' in text:stop='CAPTURE_REJECT';break
    if 'T911_LIMIT' in text:stop='OBSERVATION_LIMIT';break
    journal=case/'capture.journal'
    if journal.exists():
     events=[json.loads(x) for x in journal.read_text().splitlines() if x.endswith('}')]
     submits=[x for x in events if x.get('kind')=='submit']
     if mode=='replay':
      reference=[json.loads(x) for x in (out/'record/capture.journal').read_text().splitlines() if x.endswith('}')]
      reference=[x for x in reference if x.get('kind')=='submit']
      for a,z in zip(submits,reference):
       if a['name']!=z['name'] or a['result']!=z['result'] or len(a['buffers'])!=len(z['buffers']):stop='SUBMIT_FIRST_DISCREPANCY';break
       for aa,zz in zip(a['buffers'],z['buffers']):
        if (case/aa['path']).read_bytes()!=(out/'record'/zz['path']).read_bytes():stop='SUBMIT_FIRST_DISCREPANCY';break
       if stop:break
     if stop:break
     if len(submits)>=9:stop='SUBMIT9';break
    if time.monotonic()-start>120:stop='WATCHDOG120';break
    time.sleep(.005)
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL)
   rc=child.wait()
 text=(case/'qemu.log').read_text(errors='replace')
 if 'T907_REJECT' in text:stop='TIME_FIRST_DISCREPANCY'
 rows=[x for x in text.splitlines() if x.startswith(('T907_REJECT','T907_CREATE','T907_EXPECTED'))]
 coverage=Counter(re.findall(r'T907_TIME .*?api=(\S+)',text))
 result=dict(coverage=dict(coverage),bink_state='Only opened movie paths available; no decoded frame/time observation',mode=mode,stop=stop or 'EXIT',returncode=rc,seconds=time.monotonic()-start,events=rows,time_calls=text.count('T907_TIME '),bink=[x for x in text.splitlines() if 'bink' in x.lower() or '.bik' in x.lower()])
 results.append(result)
 (out/'receipt.json').write_text(json.dumps(dict(status='BOUNDED_RECORD_REPLAY',equivalence_valid=False,results=results,synthetic=str(ROOT/'out/t907/synthetic.json'),build=str(build/'build.json'),pending_direct_reads=['guest translated RDTSC paths','CPU clock() and clock IDs 2/3/15 preserved live','gnm_driver cntvct','videoout counter','internal HLE deadlines and CPU/host clocks intentionally live'],fast_side_effect='real fast helper yields using live host counter; returned guest value replayed'),indent=2))
 space()
 if stop!='SUBMIT9':break
bank.close()
print(json.dumps(results))
