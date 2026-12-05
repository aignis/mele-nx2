"""Checks against conserved physical originals plus diagnostic/incomplete negative cases."""
import importlib.util,json,tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('compare',Path(__file__).with_name('compare.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
O=m.R/'out/t3536';O.mkdir(exist_ok=True)
c=m.analyze('T3264',m.R/'out/t3433/T3264-legacy-spec.json')
old=json.loads((m.R/'out/t3433/T3264-legacy-raw.json').read_text())
assert abs(c['measurement']['wall_ms_per_completed_publication']-old['wall_ms_frame'])<1e-12
assert c['protocol']['session_closed']
assert any(e.get('elapsed_ms',0)>=100000 for e in c['protocol']['off_events'])
assert ['998','1007','3200'] in c['observed_clocks_mhz']
assert not m.compare(c,c)['eligible'] # never silently certify same scene from telemetry
with tempfile.TemporaryDirectory(prefix='t3536-') as tmp:
 d=Path(tmp);build='a'*32;run='b'*32
 (d/'session.partial').write_text('RUN_BEGIN build='+build+' run='+run+'\nRUN_END build='+build+' run='+run+'\n')
 events=[dict(kind='identity',build=build,run=run),dict(event='MARK',mark_ms=1,duration_ms=100000),dict(event='DONE',elapsed_ms=100003,complete=True)]
 def write():(d/'off-autobench.jsonl').write_text('\n'.join(map(json.dumps,events)))
 write();assert not m.summarize(d,build,run)['reasons']
 (d/'emergency.log').write_text('R0V3 ON path=foo CP_DIAGNOSTIC_ONLY\n');assert m.summarize(d,build,run)['diagnostic_active']
 (d/'emergency.log').write_text('GFX_DIAG enabled\nGFX_DIAG disabled\n');assert m.summarize(d,build,run)['diagnostic_active']
 (d/'emergency.log').write_text('');events.pop();write();assert '100 s DONE incomplete' in m.summarize(d,build,run)['reasons']
result=dict(status='PASS',physical_control_build=c['build'],physical_control_run=c['run'],existing_metric_ms=c['measurement']['wall_ms_per_completed_publication'],control_classification=c['classification'],control_reasons=c['reasons'],checks=['Existing numerical result unchanged','100 s DONE and exact RUN_END checked','Clock values preserved','Unknown scene equivalence rejected','CP active with menu OFF rejected','Menu activation followed by OFF rejected','Missing DONE rejected'],required_files=['collection manifest with original sizes/SHA256','t8-telemetry.log','session.partial','off-autobench.jsonl','scene-mark.json','overlay.log/emergency.log containing unique OVERLAY MARK','all collected *.log for diagnostic activation checks'],command='python scripts/t3536/compare.py --control-run <T3264/build/run> --control-manifest <T3264/manifest.sha256.json> --candidate-run <T3490/build/run> --candidate-manifest <T3490/manifest.sha256.json> --output <comparison.json>',optional_context='--context JSON with same_scene_save_camera=true, evidence reference, identities=[[control_build,control_run],[candidate_build,candidate_run]]; otherwise descriptive only')
(O/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
