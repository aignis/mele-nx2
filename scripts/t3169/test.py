from pathlib import Path
import subprocess,json,importlib.util
W=Path(__file__).resolve().parents[2];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
# Reuse the production CP bank; alter only mocked presentation/GPU boundaries.
source=(W/'scripts/t3157/integration.py').read_text();source=source[:source.rindex('exec(compile(')];ctx={'__file__':str(__file__),'__name__':'build_template'};exec(compile(source,'CP-template','exec'),ctx);s=ctx['s']
s=s.replace("['complete','cut','writefail']","['complete','cut','writefail','inflight']")
s=s.replace('out/t3157','out/t3169').replace('/tmp/me1-build/t3157','/tmp/me1-build/t3169')
a="subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','3b6aef24:scripts/t3147/fixture.cpp'],text=True)"
s=s.replace(a,"(TASK/'scripts/t3169/fixture.cpp').read_text()")
extra=r"""
pin=B/'joint-pinned';pin.mkdir(exist_ok=True)
for name in ['t3161_joint.cpp','t3161_joint.h','lift_joint_capture.h','lift_vc_profile.h']:(pin/name).write_bytes(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','b1cf8764:runtime/switch/source/'+name]))
for src,name in [(pin/'t3161_joint.cpp','joint'),(TASK/'scripts/t3169/stubs.cpp','joint-stubs')]:
 c=cmd[:cmd.index(str(B/'trigger.cpp'))]+['-I'+str(pin),'-I'+str(W/'runtime/switch/source'),'-c',str(src),'-o',str(B/(name+'.o'))]
 c.insert(1,'-I'+str(pin));result=subprocess.run(c,capture_output=True,text=True);(O/(name+'.log')).write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr;objects.append(str(B/(name+'.o')))
"""
s=s.replace("subprocess.run(['aarch64-linux-gnu-gcc','-pthread',*objects",extra+"\nsubprocess.run(['aarch64-linux-gnu-gcc','-pthread',*objects")
exec(compile(s,'CP-plus-real-joint-module','exec'))
O=Path('/mnt/v/masseffect/me1-sw2/out/t3169');tests=json.loads((O/'test.json').read_text());reader=O/'analyze_joint_pinned.py';reader.write_bytes(subprocess.check_output(G+['show','b1cf8764:scripts/t3161/analyze_joint.py']));spec=importlib.util.spec_from_file_location('main_reader',reader);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
reports=[]
for row in tests['results']:
 run=Path(row['run']);trace=run/'sdmc:/switch/joint-main.jsonl'
 if row['mode']=='writefail':
  assert 'WRITE FAILED' in (run/'bank.log').read_text();reports.append(dict(mode='writefail',status='INCOMPLETE_IO'));continue
 cp_spec=importlib.util.spec_from_file_location('cp_reader',W/'scripts/t3157/read.py');cp_reader=importlib.util.module_from_spec(cp_spec);cp_spec.loader.exec_module(cp_reader);cp=cp_reader.run(run);assert cp[0]['status']==('INCOMPLETE' if row['mode']=='cut' else 'COMPLETE')
 report=mod.analyze(trace);(run/'joint-main-analysis.json').write_text(json.dumps(report,indent=2));rows=[json.loads(line)for line in trace.read_text().splitlines()];cuts=[x for x in rows if x['kind']=='cut'];closed=rows[-1]
 capture=json.loads(next(run.rglob('*.tickets.json')).read_text())
 assert all(c['capture']==capture['capture_id'] and c['cut']==i for i,c in enumerate(cuts));assert len(cuts)==3
 assert all(p['admitted']==p['waited']==[t] for p,t in zip([p for p in report['presentations'] if p['present_id']>=2],[102,103,104]));assert all(c['pending']==1 for c in cuts)
 assert report['status']==('INCOMPLETE_OR_AMBIGUOUS' if row['mode']=='inflight' else 'COMPLETE'),report
 assert [i['cpu_ticks'] for i in report['intervals']]==[10,10] and [i['wall_ns'] for i in report['intervals']]==[1000000,1000000] and [i['cpu_ns'] for i in report['intervals']]==[320,320]
 assert closed['pending']==closed['unassigned_admissions']==0;assert closed['loss']==(1 if row['mode']=='inflight' else 0)
 reports.append(dict(mode=row['mode'],main_status=report['status'],cp_status='INCOMPLETE' if row['mode']=='cut' else 'COMPLETE',cuts=3,tickets=[102,103,104],capture_id=capture['capture_id']))
(O/'joint-test.json').write_text(json.dumps(dict(status='PASS',reports=reports,module_commit='b1cf87640590d180b26e3cc84dad986295d84142',limits='Actual joint module + capture hooks, simulated main CPU absolute readings/snapshot and presentation; final pending present closure tested; no Horizon or physical claim'),indent=2));print('PASS joint begin/cuts/tail cut/deferred end/identity')
