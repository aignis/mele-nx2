from pathlib import Path
import subprocess,json,time
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3161-joint';B=Path('/tmp/me1-build/t3161-joint');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
b=json.loads((R/'out/t3089-bank/receipt.json').read_text());cmd=b['compile'].copy();cmd=[str(W/'scripts/t3161/joint_fixture.cpp') if x.endswith('fixture.cpp') else '-I'+str(W/'renderer/base133/layers/01') if x.startswith('-I') else x for x in cmd];cmd[cmd.index('-o')+1]=str(B/'fixture.o');cmd.insert(cmd.index('-c'),'-I'+str(W/'runtime/switch/source'));cmd.insert(cmd.index('-c'),'-I'+str(W/'renderer/base133/base'))
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:])
run(cmd,'compile.log');cmd[cmd.index('-c')+1]=str(W/'runtime/switch/source/t3161_joint.cpp');cmd[cmd.index('-o')+1]=str(B/'joint.o');run(cmd,'joint-compile.log');cmd=b['link'].copy();cmd[2]=str(B/'fixture.o');cmd.insert(3,str(B/'joint.o'));cmd[cmd.index('-o')+1]=str(O/'fixture.elf');run(cmd,'link.log');trace=O/('joint-'+str(time.time_ns())+'.jsonl');run(b['qemu'][:5]+[str(O/'fixture.elf'),str(trace)],'qemu.log');rows=[json.loads(l)for l in trace.read_text().splitlines()];cuts=[x for x in rows if x['kind']=='cut'];presents=[x for x in rows if x['kind']=='present'];assert len(cuts)==3 and len(presents)==2;assert [c['ticks'] for c in cuts]==[100,100,150];assert [c['wall_ns'] for c in cuts]==[1000,2000,3000];assert presents[0]['admitted']==[1,2] and presents[0]['waited']==[2];assert presents[1]['admitted']==[3,4] and presents[1]['waited']==[3,4];assert not any(p['admitted_overflow']or p['waited_overflow'] for p in presents);assert rows[-1]['loss']==rows[-1]['pending']==rows[-1]['unassigned_admissions']==0
(O/'result.json').write_text(json.dumps(dict(status='PASS',trace=str(trace),deltas=[dict(cpu_ticks=cuts[i+1]['ticks']-cuts[i]['ticks'],wall_ns=1000)for i in range(2)],tickets=presents),indent=2));print((O/'qemu.log').read_text())

from analyze_joint import analyze
report=analyze(trace);assert [i['cpu_ticks']for i in report['intervals']]==[0,50];assert not report['intervals'][0]['association_eligible'];assert report['intervals'][1]['association_eligible'];assert all(p['eligible']for p in report['presentations']);(O/'reader-result.json').write_text(json.dumps(report,indent=2))

import copy
for label,change,reason in [('error',lambda r:r[1].update(rc=9),'read_error'),('handle',lambda r:r[1].update(handle=8),'handle_changed_or_missing'),('frequency',lambda r:r[1].update(frequency=999),'frequency_changed_or_missing'),('backwards',lambda r:r[1].update(ticks=99),'nonmonotonic_endpoint'),('cut-gap',lambda r:r[1].update(cut=9),'capture_or_cut_discontinuity')]:
 data=copy.deepcopy(rows);change(data);p=O/(label+'.jsonl');p.write_text(''.join(json.dumps(r)+'\n'for r in data));v=analyze(p);assert reason in v['intervals'][0]['reasons'],label
for label,change in [('loss',lambda r:r[-1].update(loss=1)),('overflow',lambda r:r[3].update(admitted_overflow=1)),('generation',lambda r:r[1].update(generation=4))]:
 data=copy.deepcopy(rows);change(data);p=O/(label+'.jsonl');p.write_text(''.join(json.dumps(r)+'\n'for r in data));v=analyze(p)
 if label=='loss':assert 'loss_or_open_tail' in v['errors']
 if label=='overflow':assert not v['presentations'][0]['eligible']
 if label=='generation':assert 'publication_generation_changed' in v['intervals'][0]['association_reasons']
print('PASS reader error/handle/frequency/backwards/cut/loss/overflow/generation rejection')
