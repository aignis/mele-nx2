"""Exercise the post-access hook in the exact directed bank; no Thor access."""
import json,subprocess,sys,os
from pathlib import Path
from prepare import hook,R,O,W
rows=json.loads((R/'out/t2423-audio-order/delta.json').read_text())['sites']
s=(R/'out/t2423-audio-order/arm.S').read_text()
for i,r in enumerate(rows):
 marker=f'site{i}:\n';assert s.count(marker)==1
 s=s.replace(marker,marker+'stp x20,x24,[sp,#-16]!\n'+f'sub x20,x0,#{r["offset"]}\nsub x24,x0,#{r["offset"]}\n')
 assert s.count(r['sequence'])==1
 s=s.replace(r['sequence'],r['sequence']+hook(r,i),1)
s=s.replace('\nret\n','\nldp x20,x24,[sp],#16\nret\n')
(O/'bank-diagnostic.S').write_text(s)
c=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-march=armv8.4-a+rcpc+lse','-mno-outline-atomics',str(R/'out/t2423-audio-order/bank.c'),str(O/'bank-diagnostic.S'),str(W/'scripts/t2456/recorder.c'),'-o',str(O/'audio-bank-diagnostic')]
subprocess.run(c,check=True,capture_output=True)
p=O/'test-trace.jsonl';assert not p.exists(),'keep evidence; choose fresh output'
results=[]
for binary in ['audio-bank-arm64','audio-bank-diagnostic']:
 env=dict(os.environ,ME1_AUDIO_TRACE=str(p)) if binary.endswith('diagnostic') else dict(os.environ)
 t=subprocess.run(['qemu-aarch64-static','-cpu','max',str(O/binary)],env=env,capture_output=True,text=True,timeout=60);assert t.returncode==0,(binary,t.stderr);results.append(t.stdout)
assert results[0]==results[1]
records=[json.loads(r) for r in p.read_text().splitlines()];summary=records[-1];assert all(n>0 for n in summary['hits']);assert summary['pending']==0
for r in records[:-1]:
 row=next(x for x in rows if int(x['pc'],16)==r['pc']);assert r['ea']==r['object']+row['offset'];assert r['width']==row['width'];assert r['tid']>0
(O/'tests.json').write_text(json.dumps(dict(status='PASS_QEMU_ONLY',stdout=results,hits=summary['hits'],lost=summary['lost'],records=len(records)-1,scope='Directed bank with actual post-access hooks, EA/object/width and all PCs; native ARM remains pending'),indent=2)+'\n')
print('PASS baseline/diagnostic bank equivalent; all 11 PCs; scalar EA/object/value recorder and losses accounted')
