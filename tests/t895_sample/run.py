#!/usr/bin/env python3
from pathlib import Path
import argparse,fcntl,json,os,re,signal,socket,struct,subprocess,time,hashlib,sys
p=argparse.ArgumentParser();p.add_argument('--release-t894',action='store_true',required=True);p.parse_args()
r=Path(__file__).resolve().parents[2];out=r/'out/t895_sample';ident=json.loads((out/'identity.json').read_text())
gate=json.loads((r/'out/t895_controls/result.json').read_text())
assert gate['status']=='PASS', 'Validate local timer controls first'
assert gate['collector_sha256']==hashlib.sha256((r/'tests/t895_sample/collector.h').read_bytes()).hexdigest()==ident['collector_sha256'], 'Collector changed since validation/build'
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
# Reuse conflict detector without invoking the timed runner.
s=(r/'tests/t886/run72.py').read_text();ns={'Path':Path,'os':os,'re':re};exec(s[s.index('def conflicts('):s.index('def proc(')],ns);conflicts=ns['conflicts'];assert not conflicts(),conflicts()
lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T895 main profile',pid=os.getpid()),lock);lock.flush()
source=json.loads(Path('/home/icasula/e2-t886-pc72/out/t886/runs-main/identity.json').read_text());base=source['command'];assert not any('ME1_SAMPLE' in x for x in base), 'Remove inherited sampler options explicitly';env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}
results=[]
for window in [1,2]:
 case=out/str(window);case.mkdir(exist_ok=False)
 with socket.socket() as sk:sk.bind(('127.0.0.1',0));port=sk.getsockname()[1]
 cmd=base[:-1]+['-g',str(port),'-E','ME1_SAMPLE_FILE='+str(case/'rawsamples.bin'),'-E','ME1_SAMPLE_META='+str(case/'timer.jsonl'),ident['binary']]
 (case/'command.json').write_text(json.dumps(cmd));roles=set();main=None;offset=0;pending='';flip=0;armed=False;start=time.monotonic();next_scan=start;bad=[];flips=[]
 with (case/'qemu.log').open('w') as log,(case/'gdb.log').open('w') as gl:
  child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=case,env=env,start_new_session=True)
  gcmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q','-batch',ident['binary'],'-ex','set pagination off','-ex','set confirm off','-ex','target remote :'+str(port),'-ex','p/x &host_sample','-ex','info files','-ex','break host_sample','-ex','continue','-ex','info threads','-ex','info registers pc x0 x1 x2','-ex','p/x ((ucontext_t*)$x2)->uc_mcontext.pc','-ex','p/x ((ucontext_t*)$x2)->uc_mcontext.regs[28]','-ex','detach']
  (case/'gdb-command.json').write_text(json.dumps(gcmd));gdb=subprocess.Popen(gcmd,stdout=gl,stderr=subprocess.STDOUT)
  reason='';last=start
  try:
   while child.poll() is None:
    now=time.monotonic()
    with (case/'qemu.log').open(errors='replace') as f:f.seek(offset);chunk=f.read();offset=f.tell()
    pending+=chunk;lines=pending.split('\n');pending=lines.pop()
    for line in lines:
     m=re.search(r'T84_ROLE tid=(\d+) role=guest slot=-1\b',line)
     if m:roles.add(int(m[1]));assert len(roles)==1;main=int(m[1])
     if line.startswith('T886_FLIP '):
      row={k:int(v,16) if k in ['hash','mask'] else int(v) for k,v in re.findall(r'(\w+)=([-\da-f]+)',line)};flips.append(row);flip=row['id'];last=now
    if flip>=30 and main and not armed:
     armed=True;(case/'maps.txt').write_text(Path(f'/proc/{child.pid}/maps').read_text());(case/'tasks.json').write_text(json.dumps(dict(pid=child.pid,main_tid=main,roles=sorted(roles),flip=flip,stat=Path(f'/proc/{child.pid}/task/{main}/stat').read_text()),indent=2))
    if now>=next_scan:
     bad+=conflicts(child.pid);next_scan=now+1
    if bad:reason='CONFLICT';break
    if flip>=330 and (case/'timer.jsonl').exists() and '\"event\":\"disarmed\"' in (case/'timer.jsonl').read_text():reason='FLIP330';break
    if now-last>120 or now-start>600:reason='TIMEOUT';break
    time.sleep(.0005)
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL)
   child.wait(timeout=10)
   if gdb.poll() is None:gdb.kill()
   grc=gdb.wait(timeout=10)
 raw=(case/'rawsamples.bin').read_bytes();assert len(raw)%64==0
 rows=list(struct.iter_unpack('<QQqQQQQQ',raw));accepted=[x for x in rows if x[1]==main and x[2]==-1];text=(case/'qemu.log').read_text()
 with (case/'samples.log').open('w') as f:
  for l in text.splitlines():
   if 'T84_ROLE ' in l:f.write(l+'\n')
  for x in rows:f.write('HOST_SAMPLE n=%d tid=%d slot=%d host_pc=0x%x x19=0x%x x26=0x%x x27=0x%x x28=0x%x\n'%x)
 (case/'flips.json').write_text(json.dumps(flips))
 meta=[json.loads(l) for l in (case/'timer.jsonl').read_text().splitlines()]
 assert [x['event'] for x in meta]==['created','boundary_ack','armed','boundary_ack','disarmed'],meta
 timer=meta[-1];assert timer['tid']==main
 assert reason=='FLIP330' and grc==0 and not bad, 'Incomplete/invalid window'
 assert all(x['ack_tid']==main and x['ack_slot']==-1 for x in [meta[1],meta[3]])
 assert [x['flip'] for x in [meta[1],meta[3]]]==[30,330]
 assert timer['cpu_delta_ns']>=10_000_000_000, 'Insufficient CPU window for 5% gate'
 accounted=sum(timer[k] for k in ['delivered','overruns','drained','drained_overruns'])
 assert abs(accounted-timer['cpu_delta_ns']/timer['period_ns'])/(timer['cpu_delta_ns']/timer['period_ns'])<=.05, 'CPU count gate failed'
 assert not any(timer[k] for k in ['write_errors','write_errno','foreign_signals','counter_overflow']),timer
 assert timer['delivered']==len(rows) and len(accepted)==len(rows) and rows
 assert all(x[0]==i+1 and x[3]>0 and x[3]%4==0 for i,x in enumerate(rows))
 assert not any(e in text for e in ['HOST_CRASH','HOST_BLOCK_FAULT','VC_MOCK_VIOLATION','uncaught target signal'])
 result=dict(pc_samples_complete=timer['overruns']==timer['drained_overruns']==0,timer=timer,window=window,reason=reason,main_tid=main,records=len(rows),accepted=len(accepted),wrong_tid=sum(x[1]!=main for x in rows),wrong_slot=sum(x[2]!=-1 for x in rows),gdb_rc=grc,conflicts=bad,wall_seconds=time.monotonic()-start,metric='thread_cpu timer samples; provisional until timer gates validated',errors=[e for e in ['HOST_CRASH','HOST_BLOCK_FAULT','VC_MOCK_VIOLATION','uncaught target signal'] if e in text]);results.append(result)
 (case/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
 if reason!='FLIP330' or not accepted or grc:break
(out/'runs.json').write_text(json.dumps(results,indent=2))
lock.seek(0);lock.truncate();json.dump(dict(owner=None,previous_owner='E1 T895 profile',status='released'),lock);lock.flush()
