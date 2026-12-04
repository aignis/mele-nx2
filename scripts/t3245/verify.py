"""Physical regression: contradictory wait deltas must preserve CPU observations."""
import json,csv,subprocess,importlib.util
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3245';d=json.loads((O/'result.json').read_text());frames=d['frames'];assert d['identity_verified'] and d['joint_cuts']==[0,1,2,3] and d['post_third_DONE_cut'] and d['RUN_END'];assert d['joint_footer'][0]['loss']==d['frame_footer'][0]['loss']==d['frame_footer'][0]['open_waits']==d['present_footer']['dropped']==0
assert [f['admitted']for f in frames]==[[1660],[1661],[1662]]==[f['waited']for f in frames]
assert [f['coverage']['waits']for f in frames]==[False,False,True]
for f in frames:
 assert f['coverage']['main'] and f['coverage']['threads'] and len(f['threads'])==39 and len({tuple(t['identity'][:2])for t in f['threads']})==39
 assert len([t for t in f['threads']if 1 in t['binding_roles']])==1
 assert abs(f['wall_ms']-f['main_cpu_ms']-f['unattributed_ms']-sum((f['waits_nonexecuting_ms']or{}).values()))<1e-8
assert d['scene_identification']['valid']==0
with (O/'frames.csv').open('w',newline='')as f:
 w=csv.writer(f);w.writerow(['cuts','wall_ms','main_cpu_ms','waits_valid','waits_nonexecuting_ms','unattributed_ms','CP_cpu_ms','known_39_thread_cpu_ms','admitted','waited'])
 for r in frames:w.writerow([str(r['cuts']),r['wall_ms'],r['main_cpu_ms'],r['coverage']['waits'],json.dumps(r['waits_nonexecuting_ms']),r['unattributed_ms'],r['CP_cpu_ms'],r['known_threads_cpu_ms'],str(r['admitted']),str(r['waited'])])
with (O/'threads.csv').open('w',newline='')as f:
 w=csv.writer(f);w.writerow(['cuts','tid','generation','slot','role','binding_roles','cpu_ns','valid','coverage'])
 for r in frames:
  for t in r['threads']:w.writerow([str(r['cuts']),*t['identity'],str(t['binding_roles']),t['cpu_ns'],t['valid'],t['coverage']])
# Compare existing stale T3193 lifecycle input to baseline semantics, rather than its old numeric literals.
ns={'__file__':str(W/'scripts/t3191/read.py'),'__name__':'baseline'};exec(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','dabba2b4:scripts/t3191/read.py'],text=True).lstrip('\ufeff'),ns)
s=importlib.util.spec_from_file_location('new',W/'scripts/t3191/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);path=R/'out/t3187/missing_exit.jsonl';a=ns['read'](path)['frames'][1];b=m.read(path)['frames'][1]
for k in ['coverage','main_cpu_ns','known_thread_cpu_ns','total_thread_cpu_ns','unattributed_nonexecuting_ns']:assert a[k]==b[k]
(O/'verification.json').write_text(json.dumps(dict(status='PASS_PHYSICAL_ROWS_AND_PARTIAL_COVERAGE',frames=3,known_threads_per_frame=39,CP_once=True,contradictory_waits_retained_without_clamping=True,legacy_missing_exit_semantics_unchanged=True,legacy_T3193_test='Existing literals expect10/25ns but current fixture baseline is8/23ns; baseline comparison passes. Original files not altered.'),indent=2));print('PASS physical three frames, 39 identities, CP once; wait inconsistency preserves CPU; lifecycle baseline unchanged')
