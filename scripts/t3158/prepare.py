"""Prepare session identity and explicit unresolved joins before producer handoff.
No NRO is linked and no console configuration is changed by this command.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3158';O.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(W/'scripts/t3155/prepare.py')],check=True)
base=json.loads((R/'out/t3155/prelink.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
proposal=dict(
 task='T3158',status='WAIT_PRODUCERS_NO_LINK',
 base=dict(nro=base['control_nro'],sha256=base['control_sha256'],identity_sha256=base['identity_sha256']),
 candidate=dict(nro='out/t3158/T3158-joint-cp.nro',sha256=None,producer_commits=None,link_commit=None),
 session=dict(scene='Normandy',save='same accepted physical save; fingerprint pending',camera='unchanged after load',clocks_mhz=dict(cpu=998,gpu=1007,emc=3200),settings='snapshot all overlay settings and probe configs before run; actual values pending',gfx_diag='record actual enabled/disabled in run; no OFF performance attribution',capture='joint CP diagnostic',mark=dict(count=1,source='OVERLAY MARK',tramo=None,timestamp_ns=None),close='all streams must close; no implicit zero for absent streams'),
 proposed_keys=dict(status='PROPOSED_NOT_AGREED',session=['build','run'],capture=['mark_timestamp_ns','capture_generation'],cp_frame=['capture_generation','local_cp_frame'],present=['present_generation','present_id'],ticket=['capture_generation','ticket'],relation='CP frame/ticket/present are many-to-many; require persisted boundary records, never equate integer IDs'),
 existing_points=[
 dict(source='runtime/switch/source/lift_overlay.c',symbol='marker handler',meaning='One UI action logs OVERLAY MARK, invokes lift_vc_present_mark, lift_profile_mark and lift_r0v3_ack_status; execution order is not an atomic common boundary'),
 dict(source='runtime/switch/source/t2736/capture.cpp',symbol='RV_FRAME',meaning='Calls r0seg_frame and r0p_frame; local cuts can race publication; must persist actual relation to coherent present snapshot'),
 dict(source='runtime/switch/source/lift_threads.c',symbol='lift_threads_sample_cpu',meaning='Main handle g_main_os_handle; svcGetInfo ThreadTickCount and armGetSystemTickFreq reusable; current prev_main is sampler-private and cannot be shared/reset for frame capture'),
 dict(source='runtime/switch/source/lift_session.c',symbol='lift_profile_sample',meaning='Five-second SAMPLER deltas cannot identify main time on the three local CP frames'),
 ],
 unresolved=[
 'E1/T3150: exact published snapshot state flags and generation/ID fields; coherent counters do not alone map CP frame cuts',
 'E3/T3157: common mark/generation in profile/segments/cpu; ticket0 remains unknown; active premark ticket must be handled explicitly',
 'Main frame sampler: independent absolute tick/handle/wall endpoints at the persisted same cuts; handle changes, errors, loss and open edges invalidate deltas',
 'Trace current retained IDs start at capture-local prefix; no assumed equality to CP frames or profile frames',
 'Per-frame main wall is elapsed boundary time; CP resumed wall, CP total wall and present waits overlap and must not be summed',
 'GFX_DIAG mode and CPU/opcode profile mode compatibility must come from producer, not be inferred',
 'Visible status when menu closed must be checked in final candidate bank image',
 ],
 gates=['producer compile receipts bind source blobs to exact changed objects','unchanged control inputs retained by hash','clean link from integration/me1','check_nro and effective ISA audit','full session boot/menu/load/Normandy/one mark/drain/exit with final reader','identity, loss, generation, discontinuity, frame-count and ambiguous-join rejection cases','final visible status image with menu closed'],
 linking='Use exact control-input command and replace only explicit producer object/member deltas. T3143 overlap objects are excluded unless separately authorized.',
)
(O/'session-plan.json').write_text(json.dumps(proposal,indent=2)+'\n')
(O/'control-inputs.json').write_text(json.dumps(base,indent=2)+'\n')
print('PREPARED T3158 accepted base; identities and joins explicit; WAIT_PRODUCERS_NO_LINK')
