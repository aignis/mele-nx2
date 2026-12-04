"""Read-only T3280 coverage audit. No build, bank rerun, FTP or ref mutation.
Run under WSL: python3 scripts/t3293/audit.py
"""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3293';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
C='8bef11c8915ab6637959c4c8d9b736f07732db5f'
def git(*a):return subprocess.check_output(G+list(a),text=True).strip()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
evidence=[]
for name in ['delivery.json','link-selection.json','check_nro.log','bank/result.json','bank-selection-binding.json','layout-gate.json','handoff.json','run-link.sh']:
 p=R/'out/t3280'/name;evidence.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
d=load(R/'out/t3280/delivery.json')
for row in d['files']:
 p=Path(row['path']);assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes'];evidence.append(row)
refs={r:git('rev-parse',r) for r in ['integration/me1','entrega/3280-joint-nro']}
assert all(c==C for c in refs.values())
remote=dict((line.split()[1],line.split()[0]) for line in git('ls-remote','origin',*[f'refs/heads/{r}' for r in refs]).splitlines())
assert all(remote['refs/heads/'+r]==C for r in refs)
ancestors={}
for short in ['04641327','f2c62b18','dc992b50','b117c298','d3e1ddbd']:
 full=git('rev-parse',short);is_ancestor=subprocess.run(G+['merge-base','--is-ancestor',full,C]).returncode==0;ancestors[short]=dict(commit=full,is_ancestor=is_ancestor)
 if not is_ancestor:
  assert short=='f2c62b18'
  paths=git('ls-tree','-r','--name-only',full,'scripts/t3279').splitlines()
  matches={p:git('rev-parse',full+':'+p)==git('rev-parse',C+':'+p) for p in paths}
  assert all(matches[p] for p in paths if Path(p).name in ['read.py','fields.json','test.py']),matches
  ancestors[short].update(integration_mode='ported own reader/fields/test without branch ancestry; composition gate and layout hashes updated by T3280',exact_blob_matches=matches)
sel=load(R/'out/t3280/link-selection.json')['selected']['switch']
selected={p:h for p,h in sel.items() if any(k in Path(p).name for k in ['capture_context','scene_','t3187','t3161','r0v3_capture','lift_threads','off_bench','autobench','runtime_lift'])}
for p,h in selected.items():assert sha(p)==h
source_receipts=[]
for name in ['t3179/lift_capture_context.o.receipt.json','t3179/lift_scene_observe.o.receipt.json','t3179/lift_scene_switch.o.receipt.json','t3192-build/lift_threads.o.receipt.json','t3228/t3187_frame.o.receipt.json']:
 p=R/'out'/name;rec=load(p)
 for s in rec['sources']:
  blob=subprocess.check_output(G+['show',s['commit']+':'+s['git_path']]);target=O/(Path(s['git_path']).name+'.selected-source');target.write_bytes(blob)
  source_receipts.append(dict(receipt=str(p),receipt_sha256=sha(p),commit=s['commit'],git_path=s['git_path'],blob_sha256=hashlib.sha256(blob).hexdigest(),inspection_copy=str(target)))
# Assertions are coverage witnesses from pinned code, not execution claims.
def body(p):return subprocess.check_output(G+['show',C+':'+p],text=True)
witnesses={
 'bank_simulates_cpu':'cpu_main_ms=1000 cpu_cp_ms=500' in body('scripts/t3280/bank.py'),
 'reader_does_not_infer_overlap':'no ticket association or overlap inferred' in body('scripts/t3279/read.py'),
 'off_rejects_diagnostics':'(lift_diag_enabled&&lift_diag_enabled())' in body('runtime/switch/source/lift_off_bench.c'),
 'timer_100s_only':'now-s->mark_ms>=100000' in body('runtime/switch/source/lift_autobench.c'),
 'joint_requires_four_cuts':'r.cut_count<4||!post_done_cut' in body('runtime/switch/source/t3161_joint.cpp'),
 'distinct_ticket_lists':'p.admitted' in body('runtime/switch/source/t3161_joint.cpp') and 'p.waited' in body('runtime/switch/source/t3161_joint.cpp'),
 'threads_reader_limits_registry':'unregistered threads not accredited' in body('scripts/t3191/read.py'),
 'scene_readiness_unknown':'readiness_unknown' in (O/'lift_scene_observe.c.selected-source').read_text(),
 'context_single_reservation':'atomic_compare_exchange_strong(&reserved,&zero,1)' in (O/'lift_capture_context.c.selected-source').read_text(),
}
assert all(witnesses.values()),witnesses
matrix=[
 dict(area='principal/CP',existing='SAMPLER CPU per interval and image denominator; joint-main absolute main CPU; CP profile/segments and frame role records selected.',gap='T3280 bank injects main/CP CPU. No final selected end-to-end joint/frame/CP correlation; OFF image metric cannot establish overlap.',reuse=['scripts/t3279/read.py','scripts/t3168/read.py','scripts/t3191/read.py'],required='Cross-link main, CP segments and all-thread CPU by identical build/run/mark/capture/generation and real cuts; retain independent wall intervals; no sum of thread CPU into frame wall.'),
 dict(area='all game threads',existing='Selected t3192 lift_threads registry includes main, guest slots, auxiliary registry and bound roles; lifetime endpoints and alias checks exist.',gap='Registry coverage only; no final bank proving all creation/exit paths and CP alias deduplication. Query failures, contention or unregistered threads preclude complete CPU totals.',reuse=['runtime/switch/source/lift_frame_accounting.h','scripts/t3191/read.py'],required='Census every game pthread/threadCreate/guest and role path against registry; preserve tid/generation/handle/role and diagnostic flags; test birth/exit between cuts, failed queries, cap overflow and aliases. Unknown remains unknown.'),
 dict(area='main waits',existing='Selected t3187 ledger has exclusive CPU/wall bins and raw boundaries; LF_TICKET/GPU/LOCK/CONDITION/SEMAPHORE/TIMER/SPIN/EVENT/FLIP/JOIN/IO.',gap='OFF bank does not execute selected wait ledger or establish coverage of blocking call sites.',reuse=['runtime/switch/source/lift_frame_accounting.h','scripts/t3191/read.py'],required='Exercise actual selected wait wrappers including nested waits and cut-crossing waits; report exclusive nonexecuting time and explicit residual; reject negative or inconsistent endpoints without clamping.'),
 dict(area='admitted versus waited tickets',existing='t3161 separate lists; backend WaitTicket hook; admission implementation may reside in selected library sources outside current integrated source tree.',gap='No OFF bank coverage or final proof of admission hook selection and identity association.',reuse=['runtime/switch/source/t3161_joint.cpp','scripts/t3164/read.py'],required='Bind admission hook to selected object/source receipt; test admitted-but-not-waited, multiple tickets, missing associations and overflow; never divide frame CPU among tickets.'),
 dict(area='RV_FRAME C0..C3',existing='joint footer enforces >=4 cuts and post-DONE cut; CP capture keeps tail enabled.',gap='T3280 image bank publishes simulated outcomes rather than real RV_FRAME/DONE stream.',reuse=['scripts/t3195/read.py','scripts/t3168/read.py','scripts/t3191/read.py','runtime/switch/source/t2736/capture.cpp'],required='One selected-source bank must retain final RV_FRAME after third DONE and validate joint+frame footers; missing C3 stays incomplete. Reconcile exact intervals rather than equating ticket with frame.'),
 dict(area='images/blanks/failures',existing='T3280 selected Snapshots->SAMPLER->reader bank PASS with coherent identities and separate image/blank/failure counts.',gap='Actual GPU/time/CPU/presentation callbacks simulated; no physical attribution or FPS guest; cumulative outcomes not yet joined to RV_FRAME cuts.',reuse=['scripts/t3280/bank.py','scripts/t3279/read.py','renderer/switch_videocore/include/t8_frame_profile.h'],required='Keep current metric/limits; snapshot outcomes at same cuts or provide explicit identity mapping with incomplete flags; do not infer guest FPS or 85ms guest threshold.'),
 dict(area='scene/save/camera',existing='Selected scene menu/loading/mark witnesses and bounded memory anchors.',gap='Scene observer explicitly says readiness unknown and lets manual CP continue on rejection; scene/save/camera equality is not established by T3280 bank.',reuse=['out/t3179/lift_scene_observe.o.receipt.json','out/t3179/lift_scene_switch.o.receipt.json'],required='Bind save/config hashes and observed scene/camera anchors per phase. Establish readiness predicate or visibly wait for one initial user scene confirmation; no timed keypress alone treated as scene proof.'),
 dict(area='settings/clocks',existing='SAMPLER clocks and reader exact expected 998/1007/3200 MHz; scene calibration infrastructure.',gap='Bank clock string is fabricated. No sealed phase manifest of applied settings or clock continuity; controls need same scene/save/camera/clocks.',reuse=['scripts/t3279/read.py','runtime/switch/source/lift_session.c'],required='Record requested/applied settings and live CPU/GPU/EMC clocks throughout each phase; hash initial configs and restoration receipt; invalidate drift or unknown settings.'),
 dict(area='integrity/closure',existing='SHA-bound NRO/ELF/map and selection; check_nro PASS; PARTIAL_DIAGNOSTIC; capture IO and RUN_END bank gates.',gap='ISA/review/visual final verdicts pending; scene observer uses direct stdio rather than tracked capture IO; no combined reader joins all originals and required footers.',reuse=['out/t3280/delivery.json','runtime/switch/source/lift_capture_exit.c','scripts/t3168/read.py'],required='One receipt lists each phase original hash/size/identity, closure/loss/errors and eligibility; route scene manifest IO into aggregate error result; retain artifact-specific PASS without claiming global provenance.'),
 dict(area='automated phases/progress/exit and milestone #13',existing='Load-plan parser, 100s OFF timer and visible progress/automatic IO close/launcher acknowledgement.',gap='Current timer is 100s, not 10min. OFF rejects diagnostics, capture context reserves once and capture_exit expects single final closure; no proven phase reset/transition. OFF-only cannot satisfy #857/#860/#863.',reuse=['runtime/switch/source/lift_autobench.c','runtime/switch/source/lift_off_bench.c','runtime/switch/source/lift_capture_exit.c','runtime/switch/source/lift_overlay.c'],required='Implement explicit bounded phase state machine with per-phase identity/closure and deferred final launcher exit. Add 600s monitored gameplay phase if claiming #13; preserve diagnostic and OFF units separately.'),
]
phases=[
 dict(order=0,name='preflight/load/settle',actions='Seal NRO/build/run, save/config hashes, scene/camera anchors and settings; execute existing load plan if validated; show pending readiness and abort timeout. One scene-ready mark starts sequence.'),
 dict(order=1,name='joint CP diagnostic',actions='Arm existing CP totals/segments + joint-main + frame-cpu-waits + scene witness and outcome snapshots together. Capture three selected tickets with C0..C3 real RV_FRAME, post-third-DONE tail, all-thread registry and wait bins. Show progress and completeness; close files per phase without launcher exit.'),
 dict(order=2,name='settle then candidate OFF',actions='Stop diagnostics with validated drain; retain same scene/camera; snapshot new epoch and rebaseline sampler; run current 100s OFF three windows with image/blank/failure accounting. Never combine this CPU interval with joint capture. Persist actual settings/clocks.'),
 dict(order=3,name='10min stability if #13 remains acceptance',actions='Run autonomous 600s gameplay telemetry, live elapsed/progress, explicit stall/IO failure and bounded cleanup. Existing 100s timer is insufficient; report this phase independently from short performance windows.'),
 dict(order=4,name='seal/restore/exit',actions='Seal phase manifest with required artifacts, footer and identity checks; fsync/close; restore settings/configurations; render final saved/incomplete result and acknowledge final image before launcher exit.'),
]
controls='The #860 F4-V1+T2592 OFF and T3143 OFF controls remain distinct binary runs. A mode in the new NRO cannot be labelled either control without equivalence proof. Reuse an existing launcher-chain mechanism only after support is verified; otherwise list separate automatic timed launches in the same sitting. This audit establishes no chain support and makes no console request.'
acceptance=[
 'Do not compile or request console until concrete source changes and the phase/reader contract are agreed.',
 'Before physical request: one bank from exact next selected sources exercising diagnostic-to-OFF transition, true fixture RV_FRAME/DONE order, all-thread/waits/tickets identity joins and all required footers; classify OS/GPU/time simulation explicitly.',
 'Negative cases: missing final cut, missing/duplicate ticket, unregistered/failed/short-lived thread, alias, lost event, mixed generation/phase, clock drift, scene unknown, IO failure, repeated button, drain timeout, phase reset failure; aggregate must remain incomplete.',
 'Run combined reader on same bank originals; every required measurement must be present or explicitly unknown and prevent complete-diagnostic acceptance.',
 'Legible final rasterized progress/error/results with menu closed for every phase; full sources-to-selection binding plus check_nro, ISA, review and visual on same final SHA.',
 'Physical measurement and improvement against accepted controls remain separate evidence; no claim that bank establishes performance or #13 console stability.',
]
result=dict(task='T3293',status='COVERAGE_INCOMPLETE_NO_PHYSICAL_REQUEST',candidate_commit=C,nro_sha256=d['files'][3]['sha256'],refs=refs,remote_refs=remote,integrated_ancestors=ancestors,evidence=evidence,selected_inherited_diagnostic_objects=selected,selected_source_receipts=source_receipts,static_witnesses=witnesses,coverage=matrix,proposed_automatic_phases=phases,controls=controls,required_gates=acceptance,unchanged='No build, relink, bank rerun, NRO/selection edit, integration ref update or FTP.',T3292='Identity/evidence portion captured here; handoff approval withheld pending coverage and final verdicts.')
(O/'coverage.json').write_text(json.dumps(result,indent=2)+'\n')
print('T3293: 10 coverage areas; incomplete for full diagnostic; refs/ancestors and artifact hashes verified; no tests repeated.')


