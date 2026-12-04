raise SystemExit("T3179 bank qualification withdrawn by T3212; run scripts/t3213/test.py with strict C0..C3 and duplicate admission checks")
from pathlib import Path
import subprocess,json,importlib.util
W=Path(__file__).resolve().parents[2];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
# Reuse the production CP bank; alter only mocked presentation/GPU boundaries.
source=(W/'scripts/t3157/integration.py').read_text();source=source[:source.rindex('exec(compile(')];ctx={'__file__':str(__file__),'__name__':'build_template'};exec(compile(source,'CP-template','exec'),ctx);s=ctx['s']
s=s.replace("['complete','cut','writefail']","['complete','two-cuts','five-cuts','cpuerror','noobs','cut','writefail','inflight']")
s=s.replace('out/t3157','out/t3179').replace('/tmp/me1-build/t3157','/tmp/me1-build/t3179')
a="subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','3b6aef24:scripts/t3147/fixture.cpp'],text=True)"
s=s.replace(a,"(TASK/'scripts/t3179/fixture.cpp').read_text()")
extra=r"""
pin=B/'joint-pinned';pin.mkdir(exist_ok=True)
for name in ['t3161_joint.cpp','t3161_joint.h','lift_joint_capture.h','lift_vc_profile.h']:(pin/name).write_bytes((W/'runtime/switch/source'/name).read_bytes())
for src,name in [(pin/'t3161_joint.cpp','joint'),(TASK/'scripts/t3179/stubs.cpp','joint-stubs')]:
 c=cmd[:cmd.index(str(B/'trigger.cpp'))]+['-I'+str(pin),'-I'+str(W/'runtime/switch/source'),'-c',str(src),'-o',str(B/(name+'.o'))]
 c.insert(1,'-I'+str(pin));result=subprocess.run(c,capture_output=True,text=True);(O/(name+'.log')).write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr;objects.append(str(B/(name+'.o')))
"""

extra += '''
for name in ['lift_capture_context','lift_capture_exit','lift_scene_observe','lift_calibration']:
 c=['aarch64-linux-gnu-gcc','-std=c11','-D_GNU_SOURCE','-DLIFT_CAPTURE_EXIT_TEST','-g','-O1','-I'+str(W/'runtime/switch/source'),'-c',str(W/'runtime/switch/source'/(name+'.c')),'-o',str(B/(name+'.o'))]
 subprocess.run(c,check=True);objects.append(str(B/(name+'.o')))
'''
s=s.replace("#include <string.h>","#include <string.h>\n#include \"lift_capture_context.h\"")
s=s.replace(" if mode in ('complete','cut'):"," if False:")
s=s.replace("subprocess.run(['aarch64-linux-gnu-gcc','-pthread',*objects",extra+"\nsubprocess.run(['aarch64-linux-gnu-gcc','-pthread',*objects")
exec(compile(s,'CP-plus-real-joint-module','exec'))

O=Path('/mnt/v/masseffect/me1-sw2/out/t3179');tests=json.loads((O/'test.json').read_text());reader=O/'analyze_main.py';reader.write_bytes(subprocess.check_output(G+['show','b1cf8764:scripts/t3161/analyze_joint.py']));spec=importlib.util.spec_from_file_location('main_reader',reader);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
cp_spec=importlib.util.spec_from_file_location('cp_reader',W/'scripts/t3157/read.py');cp=importlib.util.module_from_spec(cp_spec);cp_spec.loader.exec_module(cp)
reports=[]
for row in tests['results']:
 run=Path(row['run']);mode=row['mode'];trace=run/'sdmc:/switch/joint-main.jsonl'
 if mode in ['writefail','noobs']:
  assert mode=='noobs' or 'WRITE FAILED' in (run/'bank.log').read_text()
  if mode=='noobs':
   empty=cp.run(run);assert empty[0]['status']=='INCOMPLETE';segments=json.loads(next(run.rglob('*.segments.json')).read_text());assert not segments['global']['complete'] and segments['segments']==[]
   (run/'breakdown-analysis.json').write_text(json.dumps(empty,indent=2))
  reports.append(dict(mode=mode,status='INCOMPLETE_NO_OBSERVATIONS' if mode=='noobs' else 'INCOMPLETE_IO',writers_closed=True));continue
 rows=[json.loads(line)for line in trace.read_text().splitlines()];assert rows[0]['kind']=='identity';identity=rows[0];scene=json.loads((run/'sdmc:/switch/scene-mark.json').read_text());assert all(identity[k]==scene[k] for k in ['build','run','marker','capture','generation'])
 assert scene['memory_anchors_match']==0 and scene['not_performance_data']
 cuts=[r for r in rows if r['kind']=='cut'];expected={'two-cuts':2,'five-cuts':5}.get(mode,3);assert len(cuts)==expected
 report=mod.analyze(trace);(run/'main-analysis.json').write_text(json.dumps(report,indent=2));assert [c['cut'] for c in cuts]==list(range(expected));assert all(c['capture']==identity['capture'] for c in cuts)
 assert all(i['cpu_ticks']==10 and i['cpu_ns']==320 for i in report['intervals'] if i['eligible'])
 if mode=='cpuerror':assert all(not i['eligible'] and i['cpu_ns'] is None for i in report['intervals'])
 else:assert all(i['eligible'] for i in report['intervals'])
 if mode in ['complete','two-cuts','five-cuts'] :assert report['status']=='COMPLETE',report
 if mode=='inflight':assert report['status']=='INCOMPLETE_OR_AMBIGUOUS'
 breakdown=cp.run(run);assert breakdown[0]['status']==('INCOMPLETE' if mode=='cut' else 'COMPLETE'),breakdown
 (run/'breakdown-analysis.json').write_text(json.dumps(breakdown,indent=2))
 reports.append(dict(mode=mode,cuts=len(cuts),main_status=report['status'],cp_status=breakdown[0]['status'],writers_closed=True,identity_matches_mark=True))
(O/'joint-test.json').write_text(json.dumps(dict(status='PASS',reports=reports,limits='Actual producer, allocator, overlay action, joint recorder, exit tracker and scene exporter in AArch64 QEMU. Guest reads rejected via mocked anchors; GPU, presentation and main absolute CPU readings simulated. No NRO or physical image claim.'),indent=2));print('PASS readers, identities, seven writers, invalid main endpoints and stale visual ack')
