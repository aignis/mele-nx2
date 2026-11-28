#!/usr/bin/env python3
"""T905: finite no-debugger coverage capture. No game performance claims."""
from pathlib import Path
import argparse,fcntl,hashlib,json,os,re,signal,struct,subprocess,time,shutil
p=argparse.ArgumentParser();p.add_argument('--release-t894',action='store_true',required=True)
p.add_argument('--resume',action='store_true')
p.add_argument('--periods-ms',nargs='+',type=int,default=[10,50]);a=p.parse_args()
assert a.periods_ms[0]==10 and all(0<x<1000 for x in a.periods_ms)
root=Path(__file__).resolve().parents[2];out=root/'out/t905';out.mkdir(parents=True,exist_ok=a.resume)
reference=Path('/home/icasula/e1-t901-local-timer/out/t895_sample')
identity=json.loads((reference/'identity.json').read_text())
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T905 no-GDB coverage',pid=os.getpid(),output=str(out)),lock);lock.flush()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
space=[]
def storage(stage):
 free=shutil.disk_usage('/mnt/c').free;space.append(dict(stage=stage,free_bytes=free,wall_ns=time.time_ns()));save(out/'space.json',space)
 if free<20_000_000_000:raise RuntimeError('C: below 20 GB; pause new builds/captures')
def conflicts(exclude=None):
 s=(root/'tests/t886/run72.py').read_text();ns={'Path':Path,'os':os,'re':re}
 exec(s[s.index('def conflicts('):s.index('def proc(')],ns);return ns['conflicts'](exclude) if exclude else ns['conflicts']()
# Hash original ELF once, before timed captures. The 10ms run is aa21dbeb's
# actual binary; larger periods compile only the macro-configured main.o.
storage('before_identity');assert not conflicts(),conflicts()
assert sha(identity['binary'])==identity['binary_sha256']
old_header=Path('/home/icasula/e1-t901-local-timer/tests/t895_sample/collector.h').read_text()
new_header=(root/'tests/t895_sample/collector.h').read_text()
assert new_header.replace('#ifndef SAMPLE_PERIOD_NS\n#define SAMPLE_PERIOD_NS 10000000L\n#endif','#define SAMPLE_PERIOD_NS 10000000L')==old_header
controls=json.loads((reference.parent/'t895_controls/result.json').read_text());assert controls['status']=='PASS'
assert controls['collector_sha256']==identity['collector_sha256']
base=json.loads(Path('/home/icasula/e2-t886-pc72/out/t886/runs-main/identity.json').read_text())['command']
assert '-g' not in base and not any('ME1_SAMPLE' in x for x in base)
env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}
def binary(period):
 if period==10:return Path(identity['binary'])
 storage('before_build_'+str(period));case=out/f'build-{period}';case.mkdir()
 src=(reference/'main.c').read_text().replace(str(Path('/home/icasula/e1-t901-local-timer/tests/t895_sample/collector.h')),str(root/'tests/t895_sample/collector.h'))
 (case/'main.c').write_text(src)
 cmd=identity['commands'][0].copy()
 cmd=[str(case/'main.c') if x==str(reference/'main.c') else str(case/'main.o') if x==str(reference/'main.o') else x for x in cmd]
 cmd.insert(1,'-DSAMPLE_PERIOD_NS='+str(period*1_000_000)+'L')
 link=identity['commands'][-1].copy()
 link=[str(case/'main.o') if x==str(reference/'main.o') else str(case/'profile.elf') if x==str(reference/'profile.elf') else '-Wl,-Map='+str(case/'link.map') if x.startswith('-Wl,-Map=') else x for x in link]
 save(case/'commands.json',[cmd,link])
 for i,c in enumerate([cmd,link]):
  with (case/f'build-{i}.log').open('w') as f:subprocess.run(c,cwd='/home/icasula/e2-t886-pc72/out/t886/host-v7/project/runtime/host',stdout=f,stderr=subprocess.STDOUT,check=True)
 save(case/'identity.json',dict(binary=str(case/'profile.elf'),sha256=sha(case/'profile.elf'),period_ns=period*1_000_000,reused_perturb_sha256=sha(reference/'perturb.o')))
 storage('after_build_'+str(period));return case/'profile.elf'
def capture(exe,period,window):
 storage(f'before_capture_{period}_{window}');assert not conflicts(),conflicts()
 case=out/f'{period}ms-{window}';case.mkdir()
 cmd=base[:-1]+['-E','ME1_SAMPLE_FILE='+str(case/'raw.bin'),'-E','ME1_SAMPLE_META='+str(case/'timer.jsonl'),str(exe)]
 save(case/'command.json',cmd);assert '-g' not in cmd
 fields=subprocess.check_output(['aarch64-linux-gnu-readelf','-W','-S',str(exe)],text=True)
 m=re.search(r'\] \.text\s+PROGBITS\s+([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)',fields)
 assert m;lo=int(m[1],16);hi=lo+int(m[2],16)
 offset=0;pending='';roles=set();flips=[];reason='';bad=[];start=time.monotonic();last=start;scan=start;next_space=start+15;maps=False
 with (case/'qemu.log').open('w') as log:
  child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=case,env=env,start_new_session=True)
  try:
   while child.poll() is None:
    now=time.monotonic()
    with (case/'qemu.log').open(errors='replace') as f:f.seek(offset);pending+=f.read();offset=f.tell()
    lines=pending.split('\n');pending=lines.pop()
    for line in lines:
     m=re.search(r'T84_ROLE tid=(\d+) role=guest slot=-1\b',line)
     if m:roles.add(int(m[1]))
     if line.startswith('T886_FLIP '):
      row={k:int(v,16) if k in ['hash','mask'] else int(v) for k,v in re.findall(r'(\w+)=([-\da-f]+)',line)};flips.append(row);last=now
    if not maps and flips and flips[-1]['id']>=30:
     (case/'maps.txt').write_text(Path(f'/proc/{child.pid}/maps').read_text());maps=True
    if now>=scan:bad+=conflicts(child.pid);scan=now+1
    if bad:reason='CONFLICT';break
    if now>=next_space:storage(f'capture_{period}_{window}');next_space=now+15
    meta=case/'timer.jsonl'
    if flips and flips[-1]['id']>=330 and meta.exists() and '"event":"disarmed"' in meta.read_text():reason='FLIP330';break
    if now-last>120 or now-start>600:reason='TIMEOUT';break
    time.sleep(.001)
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL)
   child.wait(timeout=10)
 storage(f'after_capture_{period}_{window}')
 save(case/'flips.json',flips)
 save(case/'acquisition.json',dict(reason=reason,roles=sorted(roles),conflicts=bad,wall_seconds=time.monotonic()-start))
 return analyze(case,exe,period,window,reason,roles,bad,time.monotonic()-start,lo,hi)
def analyze(case,exe,period,window,reason,roles,bad,wall_seconds,lo,hi):
 meta=[json.loads(x) for x in (case/'timer.jsonl').read_text().splitlines()]
 assert [x['event'] for x in meta]==['created','boundary_ack','armed','boundary_ack','disarmed'],meta
 t=meta[-1];rows=list(struct.iter_unpack('<QQqQQQQQ',(case/'raw.bin').read_bytes()))
 assert reason=='FLIP330' and len(roles)==1 and not bad
 tid=next(iter(roles));assert t['tid']==tid
 assert [x['flip'] for x in [meta[1],meta[3]]]==[30,330]
 assert all(x['ack_tid']==tid and x['ack_slot']==-1 and x['ack_wall_ns']>=x['request_wall_ns'] for x in [meta[1],meta[3]])
 assert t['cpu_end_ns']-meta[2]['cpu_ns']==t['cpu_delta_ns']>=10_000_000_000
 assert meta[0]['period_ns']==t['period_ns']==period*1_000_000
 assert not any(t[k] for k in ['write_errors','write_errno','foreign_signals','counter_overflow'])
 assert len(rows)==t['delivered']>0
 assert all(x[0]==i+1 and x[1]==tid and x[2]==-1 and x[3]>0 and x[3]%4==0 for i,x in enumerate(rows))
 text=(case/'qemu.log').read_text();assert not any(x in text for x in ['HOST_CRASH','HOST_BLOCK_FAULT','VC_MOCK_VIOLATION','uncaught target signal'])
 accounted=sum(t[k] for k in ['delivered','overruns','drained','drained_overruns'])
 expected=t['cpu_delta_ns']/t['period_ns'];error=abs(accounted-expected)/expected
 known_missing=sum(t[k] for k in ['overruns','drained','drained_overruns'])
 # Include unresolved clock/count deficit in the conservative coverage gate.
 loss=max(known_missing,max(0,int(expected)-len(rows)))/max(accounted,int(expected))
 result=dict(period_ms=period,window=window,no_gdb=True,main_tid=tid,records=len(rows),timer=t,accounted=accounted,expected=expected,count_relative_error=error,count_gate=error<=.05,known_loss_fraction=known_missing/accounted,conservative_loss_fraction=loss,coverage_gate=loss<=.01,wrong_tid=0,wrong_slot=0,wall_seconds=wall_seconds,outside_text_records=sum(not(lo<=x[3]<hi) for x in rows),outside_text_pcs=sorted({hex(x[3]) for x in rows if not(lo<=x[3]<hi)}),ack_lag_ns=[x['ack_wall_ns']-x['request_wall_ns'] for x in [meta[1],meta[3]]])
 save(case/'result.json',result);print(json.dumps(result),flush=True);return result
runs=[];receipt=dict(task='T905',base='aa21dbeb',runs=runs,gates=dict(count='PENDING',coverage='PENDING',game_overhead='PENDING_T899_EQUIVALENT_WORK'),limits='No CPU attribution to absent PCs; no optimization selected')
try:
 for period in a.periods_ms:
  exe=binary(period);pair=[]
  for window in [1,2]:
   case=out/f'{period}ms-{window}'
   if a.resume and (case/'timer.jsonl').exists():
    text=(case/'qemu.log').read_text();roles={int(x) for x in re.findall(r'T84_ROLE tid=(\d+) role=guest slot=-1\b',text)}
    fields=subprocess.check_output(['aarch64-linux-gnu-readelf','-W','-S',str(exe)],text=True)
    m=re.search(r'\] \.text\s+PROGBITS\s+([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)',fields);assert m
    lo=int(m[1],16);hi=lo+int(m[2],16)
    acquisition=json.loads((case/'acquisition.json').read_text()) if (case/'acquisition.json').exists() else dict(reason='FLIP330',conflicts=[],wall_seconds=None)
    row=analyze(case,exe,period,window,acquisition['reason'],roles,acquisition['conflicts'],acquisition['wall_seconds'],lo,hi)
   else:row=capture(exe,period,window)
   runs.append(row);pair.append(row);save(out/'receipt.json',receipt)
  if not all(x['count_gate'] for x in pair):raise RuntimeError('timer CPU count gate failed')
  if all(x['coverage_gate'] for x in pair):receipt['selected_period_ms']=period;break
 receipt['gates']['count']='PASS' if all(x['count_gate'] for x in runs) else 'FAIL'
 receipt['gates']['coverage']='PASS' if 'selected_period_ms' in receipt else 'FAIL'
except Exception as e:
 receipt['error']=repr(e);raise
finally:
 receipt['source_commit']=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
 receipt['original_10ms_binary']=identity['binary'];receipt['original_10ms_sha256']=identity['binary_sha256']
 receipt['space_checks']=space;save(out/'receipt.json',receipt)
 lock.seek(0);lock.truncate();json.dump(dict(owner=None,previous_owner='E1 T905',status='released'),lock);lock.flush()
