"""Trace envelope, loss accounting, durability faults, budgets and readable telemetry."""
from pathlib import Path
import importlib.util,json,subprocess,sys,struct,shutil,hashlib
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False,parents=True)
spec=importlib.util.spec_from_file_location('reader',r/'tools/read_gc_trace.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
commands=[]
def run(cmd,label):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,cwd=r,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/(label+'.log')).write_text(p.stdout);commands.append({'command':cmd,'rc':p.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==0,p.stdout[-4000:]
for san in [False,True]:
 tag='san' if san else 'o2';flags=['-DLIFT_TRACE_FULL=0','-O2','-g','-Wall','-Wextra','-Werror','-pthread']
 if san:flags+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie']
 run(['gcc','-std=gnu11',*flags,r/'runtime/switch/test/test_gc_trace_sink.c','-Wl,--wrap=open','-Wl,--wrap=write','-Wl,--wrap=fsync','-Wl,--wrap=close','-o',out/tag],tag+'-build')
 for mode in ([0,1,2,3,4,6,8,9] if san else [0,1,2,3,4,5,6,8,9]):
  d=out/(tag+'-'+str(mode));d.mkdir();run(['timeout','60',out/tag,mode,d],tag+'-'+str(mode))
  text=(d/'t8-telemetry.log').read_text('ascii');assert text.startswith('RUN_BEGIN build=') and text.endswith('RUN_END build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002\n');assert not (d/'t8-upstream.log').exists()
  if mode in [1,2,3]:
   error=(d/'session.partial').read_text();assert 'TRACE_ERROR build=' in error
   continue
  events=0;last=None;payloads=[]
  for record in reader.iter_trace(d/'trace.bin'):
   if record.get('header'):assert record['budget']==64*1024*1024 and record['max_payload']==4096
   elif 'status' in record:last=record['status']
   else:
    events+=1
    if mode in [0,8]:payloads.append(struct.unpack('<4Q',record['payload']))
  assert last and last['final']==1 and last['written']==events and last['queued']==0
  assert last['attempted']==sum(last[k] for k in ['accepted','dropped_busy','dropped_queue','dropped_budget','dropped_invalid','dropped_unavailable'])
  if mode in [0,8]:
   assert payloads==[(i,0x100000+i*4096,4096,3) for i in range(1,4)]
   assert 'tick=2000' in text and 'PROFILE valid=1 frames=2' in text and 'trace_written=3' in text
  if mode==4:assert last['dropped_busy']==last['dropped_queue']==last['dropped_invalid']==1
  if mode==5:assert last['dropped_budget']==1 and (d/'trace.bin').stat().st_size<=64*1024*1024
  if mode==6:assert last['attempted']==40000
 run([sys.executable,r/'tools/read_gc_trace.py',out/(tag+'-0')/'trace.bin'],tag+'-decoded')
# Corruption/truncation must be rejected, never silently interpreted as complete.
raw=(out/'o2-0/trace.bin').read_bytes()
for tag,data in [('truncated',raw[:-1]),('crc',raw[:180]+bytes([raw[180]^1])+raw[181:])]:
 p=out/(tag+'.bin');p.write_bytes(data)
 try:list(reader.iter_trace(p));assert False,tag
 except reader.TraceError:pass
run(['bash','scripts/test_profile_session.sh'],'profile-regressions')
(out/'source-hashes.json').write_text(json.dumps({str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [r/'runtime/switch/source/lift_trace_sink.h',r/'runtime/switch/source/lift_trace_sink.inc',r/'runtime/switch/source/lift_session.c',r/'runtime/switch/source/lift_nro_io.c',r/'runtime/switch/test/test_gc_trace_sink.c',r/'tools/read_gc_trace.py',r/'scripts/test_gc_trace_sink.py']},indent=2)+'\n')
print('TRACE_SINK_BINARY_DECODE_LOSSES_64M_BUDGET_TELEMETRY_O2_ASAN_UBSAN_PASS')
