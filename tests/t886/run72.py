#!/usr/bin/env python3
import argparse,fcntl,hashlib,json,os,re,signal,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def conflicts(allowed=0):
 rows=[]
 for d in Path('/proc').iterdir():
  if not d.name.isdigit() or int(d.name)==allowed:continue
  try:
   cmd=(d/'cmdline').read_bytes().split(b'\0');exe=Path(os.fsdecode(cmd[0])).name
   if exe.startswith('qemu-') or re.fullmatch(r'(.*-)?(gcc|g\+\+|cc|cc1|cc1plus|as|ld|ld.bfd|lto1|lto-wrapper|clang|clang\+\+|ninja|make)(-[0-9.]+)?',exe):
    rows.append(dict(pid=int(d.name),command=[os.fsdecode(x) for x in cmd if x]))
  except OSError:pass
 return rows
def proc(pid,tid):
 path=Path(f'/proc/{pid}/task/{tid}/stat');raw=path.read_text();x=raw.rsplit(')',1)[1].split()
 return dict(tid=tid,path=str(path),raw=raw,utime=int(x[11]),stime=int(x[12]),starttime=int(x[19]),cpu=int(x[36]),read_ns=time.monotonic_ns())
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert not conflicts(),conflicts()
lock.seek(0);lock.truncate();json.dump(dict(owner='E2 T886',pid=os.getpid(),output=str(a.out)),lock);lock.flush()
build=json.loads(a.build.read_text());assert sha(build['binary'])==build['binary_sha256'];assert sha(build['image'])==build['image_sha256']
source=Path('/home/icasula/e2-t80b-nro/out/t80b/qemu-full/101/command.json')
orig=json.loads(source.read_text())['command'];cmd=[];i=0
while i<len(orig)-1:
 if orig[i]=='-g':i+=2;continue
 if orig[i]=='-E' and orig[i+1].startswith('ME1_SAMPLE_MS='):i+=2;continue
 cmd.append(orig[i]);i+=1
cmd.append(build['binary'])
assert 'ME1_ENTRY=0x80' in cmd and 'T84_SEED=101' in cmd and cmd[:3]==['taskset','-c','0,1']
env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}
save(a.out/'identity.json',dict(build_manifest=str(a.build),build_sha256=sha(a.build),binary_sha256=sha(build['binary']),image_sha256=sha(build['image']),source_command=str(source),source_sha256=sha(source),command=cmd,changes=['new ELF72','no debugger -g','no ME1_SAMPLE_MS sampler'],host=subprocess.check_output(['uname','-a'],text=True),clock_ticks=os.sysconf('SC_CLK_TCK'),runner_sha256=sha(__file__),reservation=dict(lock=lock.name,pid=os.getpid(),initial_conflicts=conflicts()),environment=env))
results=[]
for run in [1,2]:
 case=a.out/str(run);case.mkdir();save(case/'command.json',cmd)
 preflight=conflicts();save(case/'preflight.json',dict(conflicts=preflight,monotonic_ns=time.monotonic_ns()));assert not preflight,preflight
 start=time.monotonic();last=start;offset=0;pending='';roles={};flips=[];inputs=[];submits=[];bounds={};bad=[];reason=None;next_scan=start
 with (case/'qemu.log').open('w') as log:
  child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,cwd=case,env=env)
  try:
   while child.poll() is None:
    now=time.monotonic()
    with (case/'qemu.log').open(errors='replace') as f:f.seek(offset);chunk=f.read();offset=f.tell()
    pending+=chunk;lines=pending.split('\n');pending=lines.pop()
    for line in lines:
     m=re.search(r'T84_ROLE tid=(\d+) role=(\w+) slot=(-?\d+)',line)
     if m and m[2]=='guest' and int(m[3])==-1:roles[int(m[1])]=line
     if line.startswith('T886_INPUT '):inputs.append(line)
     if line.startswith('T886_SUBMIT '):submits.append(line)
     if line.startswith('T886_FLIP '):
      row={k:(int(v,16) if k in ['hash','mask'] else int(v)) for k,v in re.findall(r'(\w+)=([-\da-f]+)',line)}
      flips.append(row);last=now
      if row['id'] in [30,150]:
       assert len(roles)==1,roles
       main_tid=next(iter(roles));snap=proc(child.pid,main_tid);snap.update(flip=row,latency_ns=snap['read_ns']-row['ns'],role_evidence=roles.get(main_tid),inputs_seen=len(inputs),submits_seen=len(submits));bounds[str(row['id'])]=snap
      if row['id']>=150:reason='FLIP150'
    if now>=next_scan:
     bad += [dict(elapsed=now-start,**x) for x in conflicts(child.pid)];next_scan=now+1
    if bad:reason='EXCLUSIVITY_VIOLATION'
    if now-last>=120:reason='STALL120'
    if now-start>=600:reason='BUDGET600'
    if reason:break
    time.sleep(.005)
   if reason is None:reason='PROCESS_EXIT'
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL)
   rc=child.wait(timeout=10)
 text=(case/'qemu.log').read_text(errors='replace')
 errors={s:text.count(s) for s in ['HOST_BLOCK_FAULT','HOST_CRASH','VC_MOCK_VIOLATION','Assertion','assertion failed','Segmentation fault','qemu: uncaught target signal','HOST_SAMPLING','HOST_SAMPLE']}
 valid=reason=='FLIP150' and set(bounds)=={'30','150'} and not bad and not any(errors.values())
 measurement=None
 if set(bounds)=={'30','150'}:
  b,e=bounds['30'],bounds['150']
  valid &= bool(b['role_evidence'] and e['role_evidence']) and b['tid']==e['tid'] and b['starttime']==e['starttime']
  ticks=e['utime']+e['stime']-b['utime']-b['stime']
  measurement=dict(tid=b['tid'],flip_emitter_tid=b['flip']['tid'],flips=120,delta_utime=e['utime']-b['utime'],delta_stime=e['stime']-b['stime'],cpu_seconds=ticks/os.sysconf('SC_CLK_TCK'),cpu_ms_per_flip=1000*ticks/os.sysconf('SC_CLK_TCK')/120,wall_seconds=(e['flip']['ns']-b['flip']['ns'])/1e9,observer_wall_seconds=(e['read_ns']-b['read_ns'])/1e9,boundary_latency_ms=[b['latency_ns']/1e6,e['latency_ns']/1e6])
 for name,data in [('boundaries',bounds),('flips',flips),('inputs',inputs),('submits',submits)]:save(case/(name+'.json'),data)
 result=dict(run=run,status='MEASURED_PENDING_EQUIVALENCE' if valid else 'BLOCKED',stop=reason,max_flip=max([x['id'] for x in flips],default=0),wall_seconds=time.monotonic()-start,measurement=measurement,errors=errors,conflicts=bad,returncode=rc,log_sha256=sha(case/'qemu.log'),role_evidence=roles)
 save(case/'result.json',result);results.append(result);print(json.dumps(result),flush=True)
f1=json.loads((a.out/'1/flips.json').read_text());f2=json.loads((a.out/'2/flips.json').read_text())
def normalized(rows):return [{k:v for k,v in x.items() if k not in ['ns','tid']} for x in rows if x['id']<=150]
eq=dict(complete_flip_sequence=[x['id'] for x in f1]==list(range(1,151)) and [x['id'] for x in f2]==list(range(1,151)),flips=normalized(f1)==normalized(f2),inputs=json.loads((a.out/'1/inputs.json').read_text())==json.loads((a.out/'2/inputs.json').read_text()),submits=json.loads((a.out/'1/submits.json').read_text())==json.loads((a.out/'2/submits.json').read_text()))
summary=dict(status='VALID_BASELINE' if all(x['status']=='MEASURED_PENDING_EQUIVALENCE' for x in results) and all(eq.values()) else 'BLOCKED_NOT_A_VALID_BASELINE',equivalence=eq,runs=results,scope='72 AArch64 QEMU CPU/runtime + VC mock; no GPU/Horizon claim')
save(a.out/'summary.json',summary)
lock.seek(0);lock.truncate();json.dump(dict(owner=None,previous_owner='E2 T886',status='released'),lock);lock.flush()
print('SUMMARY',summary['status'],eq,flush=True)
