import json,importlib.util,hashlib,subprocess,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3586';O.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def mod(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=R/'out/t3585/collection/trees/0/bf880f424149562fd71ac6f968889ea5';manifest=json.loads((R/'out/t3585/manifest.sha256.json').read_text());verified=[]
for e in manifest['files']:
 p=R/e['local'].replace('\\','/');assert p.stat().st_size==e['bytes'] and sha(p)==e['sha256'];verified.append(e)
assert len(verified)==28
nro=R/'out/t3569/CP/T3569-CP-OVERLAY-FIX-ME1.nro';assert sha(nro)=='c8069db199cac43d06876dd6fe5fe1dec0ee51f8cdae31dba7af2761dc0a5367'
delivery=json.loads((R/'out/t3585/delivery.json').read_text());assert nro.read_bytes()[64:80].hex()==delivery['build']
cid=1796474134382036896;mark=334914149131264
spec=dict(build=delivery['build'],run=delivery['run'],nro=str(nro),nro_sha256=sha(nro),marker=dict(tramo=1,timestamp_ns=mark),capture=mark,generation=2,phase='joint',epoch=3,session_log=str(r/'t8-telemetry.log'),overlay_log=str(r/'emergency.log'),joint_trace=str(r/'joint-main.jsonl'),frame_trace=str(r/'frame-cpu-waits.jsonl'),tickets_trace=str(r/f'r0v3-{cid}.bin.tickets.json'),segments_trace=str(r/f'r0v3-{cid}.bin.segments.json'),cp_binding_role=2,image_run=str(r))
identity={k:spec[k]for k in ('build','run','marker','phase','epoch','generation')}
def witness(n):p=r/n;return dict(path=str(p),sha256=sha(p))
spec['renderer_evidence']=dict(identity=identity,cuts=witness('joint-main.jsonl'),presentation_cuts=witness('present-waits.jsonl'),image=witness('scene.ppm'),image_receipt=witness('scene.json'),scene_receipt=witness('scene-mark.json'))
spec['image_adapter']=dict(image_run=str(r),image=witness('scene.ppm'),receipt=witness('scene.json'))
save('spec.json',spec);j=mod('joint',W/'scripts/t3299/read.py');full=j.read(spec);save('joint-reader.json',full)
def attempt(f):
 try:return dict(available=True,result=f())
 except (ValueError,KeyError,TypeError,OSError,AssertionError,StopIteration)as e:return dict(available=False,error=str(e))
save('subreaders.json',dict(frame=attempt(lambda:j.frame_reader.read(spec['frame_trace'])),events=attempt(lambda:j.module('t3334').extract(spec['joint_trace'],spec['tickets_trace'])),clock=attempt(lambda:j.module('t3318').read(spec['joint_trace'],spec['segments_trace'],identity))))
elf=R/'out/t3569/CP/switch.elf';prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
nm=subprocess.check_output([prefix+'nm','-n',str(elf)],text=True)
functions=['_ZNSt6chrono3_V212steady_clock3nowEv','__syscall_clock_gettime','lift_frame_end','lift_r0v3_arm','r0v3_begin','lift_capture_cp_transition','lift_capture_sequence_poll','lift_capture_write_identity','lift_session_build','lift_session_run','lift_joint_begin']
asm=''
for fn in functions:asm+=subprocess.check_output([prefix+'objdump','-d','--disassemble='+fn,str(elf)],text=True)
(O/'linked-path.txt').write_text(asm)
# The selected renderer invokes arm during initialization. Keep full symbol names for review.
(O/'clock-symbols.txt').write_text('\n'.join(l for l in nm.splitlines()if any(k in l for k in ['clock_gettime','steady_clock','system_clock','lift_r0v3_arm','lift_capture_cp_transition','lift_frame_clock_endpoint'])))
summary=dict(task='T3586',verified_files=len(verified),verified_bytes=sum(x['bytes']for x in verified),originals=verified,nro_sha256=sha(nro),elf_sha256=sha(elf),reader=dict(complete=full['complete'],core_complete=full['core_complete'],issues=full['issues']),observations={})
for n in ['emergency.log','terminal.log']:
 summary['observations'][n]=[dict(line=i,text=l)for i,l in enumerate((r/n).read_text().splitlines(),1)if ('CAPTURE_CONTROL' in l or 'CAPTURE_SCENE' in l or 'TELEMETRY_ERROR' in l)]
for n in ['joint-main.jsonl','frame-cpu-waits.jsonl']:
 rows=[json.loads(l)for l in (r/n).read_text().splitlines()];summary['observations'][n]=dict(first=rows[0],close=[x for x in rows if x.get('kind')in ['event_close','closed']],identity_count=sum(x.get('kind')=='identity'for x in rows))
summary['off_events']=[json.loads(l)for l in (r/'off-autobench.jsonl').read_text().splitlines()]
summary['absent']=[p.name for p in [r/f'r0v3-{cid}.bin',r/f'r0v3-{cid}.bin.partial',r/f'r0v3-{cid}.bin.tickets.json']if not p.exists()]

selection=json.loads((R/'out/t3569/CP/link-selection.json').read_text());source_bindings=[]
for obj in selection['objects']:
 if obj.get('member')not in ['r0v3_capture.o','lift_capture_context.o','t3161_joint.o','t3187_frame.o']:continue
 assert sha(obj['path'])==obj['sha256']
 rec=json.loads(Path(obj['receipt']).read_text())
 for x in rec['sources']:
  blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_before']
  source_bindings.append(dict(member=obj['member'],commit=x['commit'],path=x['git_path'],sha256=x['sha256_before']))
summary['selected_source_bindings']=source_bindings
first=json.loads((r/'joint-main.jsonl').read_text().splitlines()[0])['endpoint'];cut0=first['before_tick']*1000000000//first['clock']['frequency_hz']
summary['clock_analysis']=dict(overlay_mark_ns=mark,overlay_clock='armTicksToNs(armGetSystemTick), Horizon uptime ns; T3561 corrected runtime_now',generation=2,legacy_capture=cid,legacy_clock='steady_clock::now epoch count -> linked clock_gettime id4 -> __syscall_clock_gettime; initialized epoch base seconds plus elapsed CNTPCT ticks, remainder*32ns at 31.25MHz',cut0_uptime_ns=cut0,cut0_before_overlay_mark_seconds=(mark-cut0)/1e9,conversion='system tick ns = ticks*1e9/31250000 = ticks*32; marker ms = floor(mark_ns/1e6)',limit='No measured simultaneous epoch/uptime calibration retained; cannot subtract capture epoch count and overlay uptime as a duration. Clock mismatch is evidence of distinct capture paths, not itself proof of timeout causation.')
summary['findings']=[
 'First lifecycle divergence: cfg=3 selected non-explicit mode6 totals path before reserved MARK. Physical profile metadata mode6 and three legacy frame buckets/tickets2,3,4 agree; cut0 precedes MARK by87.292220032s with phase incomplete/gen0.',
 'Linked lift_r0v3_arm falls back to steady_clock when reserved_id=0; r0v3_begin mode6/non-explicit starts joint/profile/segments immediately, manual=false, settled=false, with no finish_tickets worker. Capture after three RV_FRAME closes enabled but does not settle this path until stop.',
 'First explicit coordinator failure: emergency.log line81 transition_timeout errno116 at335024160ms, after transition result0/pending and before any arm_request. Next drain_timeout_writers_pending at335034164ms. Pending is compatible with !settled; calls/enabled/settled values were not physically logged, so do not claim a register snapshot.',
 'No binary is expected for configured mode6 TOTALS_ONLY. Missing binary alone is not write failure. No manual admission means no selected manual tickets index; profile ticket buckets are not the required admission/waited-ticket contract.',
 'r0seg reports no_CP_observations with empty segments/tickets; not zero CP CPU. CPU Bernoulli/profile observations survive but cannot be joined to reserved generation2.',
 'joint common endpoints retain phase/generation sampled before mark, but build/run are fetched during serialization; linked lift_session_build/run return null after session_active clears. frame session serializes empty fallback strings. Missing identity records and null names therefore need persistent writer identity, not artificial rebinding.',
 'Joint loss6653, event loss2160, frame loss309372/tail_segments304252 and capacities16 cuts/64 events/8192 wait events mean incomplete coverage; done3_cut_count=UINT64_MAX, post_done_cut=false. Sixteen cuts are not an accredited C0..C3 after the third manual DONE.',
 'OFF interval DONE100003ms and run closure can coexist with failed joint acquisition. Existing joint reader rejects missing identity, renderer cuts, coordinator history and common-clock coverage.'
]
summary['minimal_proposal']=[
 'For coordinator-owned cfg3, suppress boot-time non-explicit mode6 auto-arm; reserve marker/generation first, complete OFF, drain/reset any legacy writer safely, then explicit manual arm with acknowledged transition. Do not merely clear settled or manufacture tickets.',
 'Snapshot immutable build/run/marker/generation when writer begins; serialize that identity before session teardown; retain session until registered writers close. Emit bounded stage/error/control-gate records for any failure.',
 'Keep profiler epoch timestamps as labeled legacy data; use common Horizon tick/ns for coordinated IDs and endpoints, or record an explicit bounded calibration. Preserve diagnostic losses and all timeout gates.'
]
summary['cross_checks']=dict(T3583='F1 errno16 sticky telemetry predates MARK; different fault. No evidence that this CP transition timeout116 is that writer contention; do not infer common root cause.',T3584='F4/Blackbox complete100007ms and valid descriptive publication intervals; T3573 complete100001ms without mutex errors. None demonstrates CP acquisition success or repaired mutex. CP timings excluded from those performance comparisons.')
summary['limits']=['Only analysis; no candidate/original changes, recompilation, new test preparation or physical request.','Image and scene evidence are preserved; scene readiness remains unknown and cannot repair identity/CP coverage.','Persistent identity teardown ordering and pending gate inferred from linked code and outputs; first writer syscall stage not retained as a physical error record.']
save('analysis.json',summary);print(json.dumps(dict(verified=len(verified),complete=full['complete'],issues=full['issues'])))
