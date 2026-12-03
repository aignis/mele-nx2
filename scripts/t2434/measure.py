"""Read-only THOR-2 measurements; use live package and nm JSON, no runtime changes."""
from pathlib import Path
import subprocess,json,time,re,sys,struct,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out'/sys.argv[1];remote=(O/'game-attempt.launched').read_text().strip();adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
def call(args,timeout=90):
 p=subprocess.run([adb,'-s','ff1a3e43',*args],capture_output=True,text=True,timeout=timeout)
 assert p.returncode==0,(args,p.stderr,p.stdout)
 return p.stdout
shell=lambda s:call(['shell',s])
pid=int(shell('cat '+remote+'/guest.pid'));base=re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+)',shell('head -c 10000 '+remote+'/startup.log')).group(1)
syms=json.loads((O/'symbols.json').read_text())
for n,src in [('read',R/'out/t2021-f0/read'),('semantic-reader',R/'out/t1984-witness-v2/semantic-reader')]:
 call(['push',str(src),remote+'/'+n]);assert shell('sha256sum '+remote+'/'+n).split()[0]==hashlib.sha256(src.read_bytes()).hexdigest()
shell('chmod 755 '+remote+'/read '+remote+'/semantic-reader')
def memory(items):
 text=shell(remote+'/read '+str(pid)+' '+' '.join(f'{a:x}:{n}' for a,n in items));return {int(l.split()[0],16):bytes.fromhex(l.split()[1]) for l in text.splitlines()}
def snapshot(label):
 t0=time.monotonic();w=json.loads(shell(remote+'/semantic-reader '+str(pid)+' '+base));assert w['status']=='PASS_TYPED_RESTORATION'
 a=[(syms['vo_flips'],8)]
 if 'ring_calls' in syms:a += [(syms['ring_calls'],8),(syms['ring_enabled'],4),(syms['ring_owner'],8)]
 a += [(syms['g_threads']+i*263744+1472,120) for i in range(48)]
 m=memory(a);threads=shell('for t in /proc/'+str(pid)+'/task/*; do echo TID ${t##*/}; cat $t/stat $t/schedstat $t/wchan; echo; done')
 slots=[]
 for i in range(48):
  b=m[syms['g_threads']+i*263744+1472];fn=struct.unpack_from('<Q',b)[0];state=struct.unpack_from('<i',b,56)[0];ptr=struct.unpack_from('<Q',b,112)[0]
  if state and ptr:slots.append(dict(slot=i,fn=hex(fn),state=state,pthread=hex(ptr)))
 ptrs=[(int(x['pthread'],16),1024) for x in slots];descriptors=memory(ptrs) if ptrs else {}
 ring={n:int.from_bytes(m[syms['ring_'+n]],'little') for n in ['calls','enabled','owner']} if 'ring_calls' in syms else None
 rec=dict(ring_witness=ring,label=label,host_monotonic=t0,elapsed_observer=time.monotonic()-t0,witness=w,counters=dict(vo_flips=int.from_bytes(m[syms['vo_flips']],'little'),lift_hle_calls=None,lift_fast_hle_calls=None,recomp_lookup_calls=None),threads=threads,slots=slots,descriptors={hex(k):v.hex() for k,v in descriptors.items()})
 with (O/'snapshots.jsonl').open('a') as f:f.write(json.dumps(rec)+'\n')
 print(label,rec['counters'],flush=True);return rec
if __name__=='__main__':
 start=snapshot('stabilization-start');time.sleep(30);last=snapshot('stabilization-end');assert start['witness']['transform_hex']==last['witness']['transform_hex']
 # CPU-clock sampling is restricted to this PID's TIDs and measures on-CPU time.
 tids=','.join(re.findall(r'TID (\d+)',last['threads']));perf=subprocess.Popen([adb,'-s','ff1a3e43','shell','simpleperf record -e cpu-clock:u -f 99 -t '+tids+' --duration 185 -o '+remote+'/cpu.perf'],stdout=(O/'perf.stdout').open('w'),stderr=(O/'perf.stderr').open('w')) if sys.argv[2]=='sample' else None
 for i in range(3):
  begin=snapshot(f'window-{i+1}-start');deadline=time.monotonic()+60
  while time.monotonic()<deadline:time.sleep(min(1,deadline-time.monotonic()))
  end=snapshot(f'window-{i+1}-end');assert begin['witness']['transform_hex']==end['witness']['transform_hex']
 if perf:
  perf.wait(timeout=30);assert perf.returncode==0
  call(['pull',remote+'/cpu.perf',str(O/'cpu.perf')])
  text=shell('simpleperf report -i '+remote+'/cpu.perf --sort tid,symbol --percent-limit 0');(O/'perf-report.txt').write_text(text)
 print('MEASURED',flush=True)
