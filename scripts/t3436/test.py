"""Run real runtime coordinator with T3350 scene adapter under ARM64 QEMU.
python3 scripts/t3436/test.py (inside WSL; sources from this checkout).
"""
import hashlib,json,subprocess,time
from pathlib import Path
W=Path(__file__).resolve().parents[2]
O=Path('/mnt/v/masseffect/me1-sw2/out/t3436')
B=Path('/tmp/me1-build/t3436');B.mkdir(parents=True,exist_ok=True)
O.mkdir(parents=True,exist_ok=True)
sources=[W/'runtime/switch/source'/f'{n}.c' for n in ['lift_capture_context','lift_off_bench','lift_capture_exit','lift_autobench','lift_scene_observe']]+[W/'tests/t3350/scene_adapter.c',W/'scripts/t3436/bank.c']
cmd=['aarch64-linux-gnu-gcc','-D_GNU_SOURCE','-std=c11','-O1','-I'+str(W/'runtime/switch/source'),*[str(p) for p in sources],'-o',str(B/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
cases={'success':'complete','reject':'arm_rejected','unconsumed-timeout':'arm_request_not_consumed_timeout','consumed-timeout':'arm_result_timeout','no-admission-timeout':'joint_no_admission_timeout','partial-timeout':'joint_timeout_missing_tickets_or_C3','false-complete':'joint_complete_without_admission','bad-mode':'arm_rejected','stale':'arm_snapshot_invalid','snapshot-missing':'arm_snapshot_missing'}
results=[]
for case,reason in cases.items():
 d=O/(case+'-'+str(time.time_ns()));d.mkdir()
 p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case],cwd=d,capture_output=True,text=True,timeout=10)
 (d/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(case,p.stdout,p.stderr)
 lines=(d/'scene-lines.log').read_text().splitlines();control=[dict(item.split('=',1)for item in line.split()[1:]) for line in lines if line.startswith('CAPTURE_CONTROL ')]
 assert lines[-1]=='RUN_END'
 assert any(x['event']=='arm_request'for x in control)
 assert any(x['event']=='transition_result' and x['transition_result']=='1'for x in control)
 assert any(x['phase']=='2'for x in control) # persisted transition
 final=control[-1];assert final['phase']=='5'and final['close_reason']==reason
 assert (final['acquisition_success']=='1')==(case=='success')
 if case!='success':assert int(final['error'])!=0
 assert any(x['arm']=='4' and x['arm_error']==str(22)for x in control) if case=='reject' else True
 results.append(dict(case=case,reason=reason,result=final,log=str(d/'scene-lines.log')));print(p.stdout.strip())
report=dict(status='PASS',cases=results,command='wsl -d Ubuntu -- python3 /mnt/v/masseffect/wt-e1-plan-runtime/scripts/t3436/test.py',sources={str(p.relative_to(W)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sources},binary_sha256=hashlib.sha256((B/'bank').read_bytes()).hexdigest(),scope='Actual runtime coordinator, OFF timer, scene observer, capture exit and I/O; T3350 scene adapter. Capture.cpp snapshot, admission and eight writer completions are controlled fixtures. No video_core, NRO or physical run. E3 must implement header contract before composition.')
(O/'tests.json').write_text(json.dumps(report,indent=2))
