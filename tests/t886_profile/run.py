#!/usr/bin/env python3
from pathlib import Path
import ctypes,fcntl,json,os,re,signal,socket,struct,subprocess,time,hashlib,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t886_profile';ident=json.loads((out/'identity.json').read_text())
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
# Reuse conflict detector without invoking the timed runner.
s=(r/'tests/t886/run72.py').read_text();ns={'Path':Path,'os':os,'re':re};exec(s[s.index('def conflicts('):s.index('def proc(')],ns);conflicts=ns['conflicts'];assert not conflicts(),conflicts()
lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T886 main profile',pid=os.getpid()),lock);lock.flush()
libc=ctypes.CDLL(None,use_errno=True)
source=json.loads(Path('/home/icasula/e2-t886-pc72/out/t886/runs-main/identity.json').read_text());base=source['command'];env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}
results=[]
for window in [1,2]:
 case=out/str(window);case.mkdir(exist_ok=False)
 with socket.socket() as sk:sk.bind(('127.0.0.1',0));port=sk.getsockname()[1]
 cmd=base[:-1]+['-g',str(port),'-E','ME1_SAMPLE_FILE='+str(case/'rawsamples.bin'),ident['binary']]
 (case/'command.json').write_text(json.dumps(cmd));roles=set();main=None;offset=0;pending='';flip=0;count=0;armed=False;start=time.monotonic();next_sample=0;next_scan=start;bad=[];flips=[];sent=[]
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
    # 3ms plus deterministic dither avoids a fixed cadence phase lock.
    if armed and now>=next_sample and flip<330:
     rc=libc.syscall(234,child.pid,main,signal.SIGALRM)
     assert rc==0,ctypes.get_errno();count+=1;sent.append(dict(n=count,flip=flip,ns=time.monotonic_ns()));next_sample=now+.003+(count%7)*.000137
    if now>=next_scan:
     bad+=conflicts(child.pid);next_scan=now+1
    if bad:reason='CONFLICT';break
    if flip>=330:reason='FLIP330';break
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
 (case/'sent.json').write_text(json.dumps(sent));(case/'flips.json').write_text(json.dumps(flips))
 result=dict(window=window,reason=reason,main_tid=main,sent=count,records=len(rows),accepted=len(accepted),wrong_tid=sum(x[1]!=main for x in rows),wrong_slot=sum(x[2]!=-1 for x in rows),gdb_rc=grc,conflicts=bad,wall_seconds=time.monotonic()-start,metric='wall samples, diagnostic only; not CPU time',errors=[e for e in ['HOST_CRASH','HOST_BLOCK_FAULT','VC_MOCK_VIOLATION','uncaught target signal'] if e in text]);results.append(result)
 (case/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
 if reason!='FLIP330' or not accepted or grc:break
(out/'runs.json').write_text(json.dumps(results,indent=2))
lock.seek(0);lock.truncate();json.dump(dict(owner=None,previous_owner='E1 T886 profile',status='released'),lock);lock.flush()
