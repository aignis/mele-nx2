from pathlib import Path
import subprocess,json,time,copy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"t3187"))
from read import read
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3192-regression');B=Path('/tmp/me1-build/t3192-regression');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True);bank=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t3089-bank/receipt.json').read_text());cmd=bank['compile'].copy();cmd=[str(W/'scripts/t3187/fixture.cpp')if x.endswith('fixture.cpp')else '-I'+str(W/'runtime/switch/source')if x.startswith('-I')else x for x in cmd]
def run(c,n):
 p=subprocess.run(c,capture_output=True,text=True);(O/n).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-3000:])
for src,name in [(W/'scripts/t3187/fixture.cpp','fixture'),(W/'runtime/switch/source/t3187_frame.cpp','collector')]:cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(B/(name+'.o'));run(cmd,name+'-build.log')
link=bank['link'].copy();link[2]=str(B/'fixture.o');link.insert(3,str(B/'collector.o'));link[link.index('-o')+1]=str(O/'fixture.elf');run(link,'link.log');trace=O/('frame-'+str(time.time_ns())+'.jsonl');run(bank['qemu'][:5]+[str(O/'fixture.elf'),str(trace)],'qemu.log');r=read(trace);assert len(r['frames'])==2 and all(f['waits_valid']and f['observed_thread_coverage_complete']for f in r['frames']);assert r['loss']==r['open_waits']==0
for i,f in enumerate(r['frames']):assert next(t for t in f['threads']if t['identity'][2]==-1)['cpu_ticks']==[4,8][i];assert f['waits'][3]['exclusive_cpu_ticks']==0
assert r['frames'][0]['known_thread_cpu_ns']==44 and r['frames'][1]['known_thread_cpu_ns']==43
assert r['frames'][0]['waits'][3]['exclusive_wall_ns']==30 and r['frames'][1]['waits'][3]['exclusive_wall_ns']==20
(O/'result.json').write_text(json.dumps(dict(status='PASS_QEMU',trace=str(trace),result=r,scope='Actual collector and ledger on AArch64 QEMU; real concurrent worker, injected absolute CPU/clock/provider. No Horizon/SVC/physical claim.'),indent=2));print((O/'qemu.log').read_text());print('PASS CPU totals 44/43, main 4/8; zero main CPU while blocked; lifecycle endpoints retained; wait wall and CPU conserve both frames')

rows=[json.loads(l)for l in trace.read_text().splitlines()];assert any(r['kind']=='wait_boundary'and r.get('resource')==88 for r in rows)
def cut_rows(rows):return [r for r in rows if r['kind']=='cut']
for label,change in [('missing_exit',lambda rows:rows.__setitem__(slice(None),[r for r in rows if not(r['kind']=='lifetime'and r['exit']==2)])),('kernel_error',lambda rows:cut_rows(rows)[1]['threads'][0].update(rc=9)),('counter_backwards',lambda rows:cut_rows(rows)[2]['threads'][0].update(ticks=0)),('frequency_change',lambda rows:cut_rows(rows)[1]['threads'][0].update(frequency=1)),('generation_change',lambda rows:cut_rows(rows)[1]['threads'][0].update(generation=7))]:
 damaged=copy.deepcopy(rows);change(damaged);q=O/(label+'.jsonl');q.write_text(''.join(json.dumps(r)+'\n'for r in damaged));bad=read(q);assert any(not t['valid']for f in bad['frames']for t in f['threads']),label
print('PASS missing final exit, kernel, counter, frequency and generation rejection')

# Native memory/UB safety uses the same real collector, provider fixture and worker.
native=O/('native-'+str(time.time_ns())+'.jsonl');binary=B/'native';compile_native=['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3187/fixture.cpp'),str(W/'runtime/switch/source/t3187_frame.cpp'),'-o',str(binary)];run(compile_native,'native-build.log');run([str(binary),str(native)],'native.log');nr=read(native);assert nr['complete']and [f['known_thread_cpu_ns']for f in nr['frames']]==[44,43];receipt=json.loads((O/'result.json').read_text());receipt['native_sanitizers']=dict(status='PASS',trace=str(native),compile=compile_native);(O/'result.json').write_text(json.dumps(receipt,indent=2));print('PASS native ASan/UBSan same two-frame bank')
