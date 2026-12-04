from pathlib import Path
import subprocess,json,sys,hashlib,time
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3192');B=Path('/tmp/me1-build/t3192');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
bank=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t3089-bank/receipt.json').read_text())
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-4000:])
for src,name in [(W/'scripts/t3192/fixture.cpp','fixture'),(W/'runtime/switch/source/t3187_frame.cpp','collector')]:
 cmd=bank['compile'].copy();cmd=[('-I'+str(W/'runtime/switch/source'))if x.startswith('-I')else x for x in cmd];cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(B/(name+'.o'));run(cmd,name+'-build.log')
link=bank['link'].copy();link[2]=str(B/'fixture.o');link.insert(3,str(B/'collector.o'));link[link.index('-o')+1]=str(O/'fixture.elf');run(link,'link.log')
results=[]
for mode in ['ticks','depth','join','lifetime','guest_lifetime','diagnostic']:
 trace=O/(mode+'-'+str(time.time_ns())+'.jsonl');run(bank['qemu'][:5]+[str(O/'fixture.elf'),str(trace),mode],mode+'.log');rows=[json.loads(l)for l in trace.read_text().splitlines()];cuts=[r for r in rows if r['kind']=='cut'];life=[r for r in rows if r['kind']=='lifetime'];wait=[r for r in rows if r['kind']=='wait_boundary'];assert len(cuts)==4
 if mode in ['ticks','depth']:
  assert cuts[1]['errors']>0 and any(r['op']==(4 if mode=='ticks'else 5)for r in wait);assert cuts[0]['threads'][0]['rc']==cuts[1]['threads'][0]['rc']==0
 if mode=='ticks':assert next(r for r in wait if r['op']==4)['rc']==77
 if mode=='join':assert [r['exit']for r in life]==[4,2] and life[0]['rc']==55
 if mode=='lifetime':assert [r['exit']for r in life]==[0,1,4,2] and life[2]['rc']==88 and len({(r['tid'],r['generation'],r['role'])for r in life})==1 and life[3]['ticks']-life[0]['ticks']==20
 if mode=='guest_lifetime':assert [r['exit']for r in life]==[0,1,2] and all(r['slot']==7 for r in life)
 if mode=='diagnostic':assert all(r['diagnostic']==1 for r in life)
 results.append(dict(case=mode,status='PASS_QEMU',raw=str(trace),sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),scope='Actual collector, auxiliary registry and join helper; mocked SDK ticks/handles and join rc. Real std::thread in lifetime case; no Horizon or physical claim.'))
(O/'result.json').write_text(json.dumps(results,indent=2));print('PASS QEMU ticks, depth, failed join, born-and-exited auxiliary, diagnostic separation; C0..C3 original rows')

# Same implementation under memory and UB instrumentation, independent host run.
binary=B/'native';run(['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3192/fixture.cpp'),str(W/'runtime/switch/source/t3187_frame.cpp'),'-o',str(binary)],'native-build.log')
for mode in ['ticks','depth','join','lifetime','guest_lifetime','diagnostic']:
 trace=O/('native-'+mode+'-'+str(time.time_ns())+'.jsonl');run([str(binary),str(trace),mode],'native-'+mode+'.log')
 results.append(dict(case=mode,status='PASS_ASAN_UBSAN',raw=str(trace),sha256=hashlib.sha256(trace.read_bytes()).hexdigest()))
(O/'result.json').write_text(json.dumps(results,indent=2));print('PASS native ASan/UBSan all six cases')
