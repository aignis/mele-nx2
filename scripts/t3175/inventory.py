"""Read-only inventory of currently ported producers; final E3 hooks pending."""
import hashlib,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3175';O.mkdir(exist_ok=True)
def item(path,producer,close,phase,error):return dict(path=path,producer=producer,close=close,phase=phase,error=error)
profile=item('<capture>.profile.json','r0p_end','lift_capture_io_close','before_exit_request','open/write/flush/sync/close retained by exit controller')
cpu=item('<capture>.cpu.json','r0s_end_capture mode6 only','lift_capture_io_close','before_exit_request','same; sampled CPU errors remain in JSON')
segments=item('<capture>.segments.json','r0seg_end after manual CP observation','lift_capture_io_close','before_exit_request','same; if first_valid=false no file is attempted, begin(3) cannot finish')
full=item('<capture>.partial (ME1CPv3)','capture writer thread mode0','footer + fflush/fsync/fclose; worker join','before_exit_request','write failure sets failure4, footer/loss status retained; not in exit controller')
waits=item('present-waits.jsonl','T3059 Start/Stop','Close deferred until active present ends; shutdown Stop fallback','before_exit_request_for_joint','currently fopen/fclose outside exit wrappers; HUD gate does not account for it')
joint=item('joint-main.jsonl','T3161 Finish','deferred End until no pending present then fclose','before_exit_request_for_joint','currently fopen/fclose outside exit wrappers; capture hooks pending')
exporter=item('UNRESOLVED: T3157 exporter path','exclusive CP ledger','UNRESOLVED','before_exit_request_for_joint','draft ledger does not yet emit a file')
logs=[item('t8-telemetry.log','lift_profile_attach','lift_session_end closes telemetry_fd','epilogue','RUN_END/fsync/close errors recorded'),item('session.partial','session reserve partial_fd','MISSING explicit close on success','epilogue_after_last_log','reservation failure closes fd'),item('emergency.log','session reserve emergency_fd','MISSING explicit close on success','epilogue_after_last_log','reservation failure closes fd'),item('t8-fatal.log','session reserve fatal_fd','MISSING explicit close on success','epilogue_after_last_log','reservation failure closes fd'),item('SD ring log (path selected by lift_log_open_sd)','g_sd_fd shared with session_log_fd','MISSING explicit close; lift_log_flush only fsyncs','epilogue_after_last_log','must close once and invalidate both aliases'),item('overlay.log','overlay_runtime_init g_overlay_log','MISSING explicit close','epilogue_after_last_HUD','must retain through actual final-result draw')]
modes=[]
for mode in (0,1,2,3,4,5,6):
    files=[] if mode==4 else [profile]
    if mode==0:files+=[full]
    if mode==6:files+=[cpu]
    modes.append(dict(mode=mode,config='cfg1 selects0; cfg2 selects5; cfg3 selects6; other modes API-only',files=files,conditional_manual_stream=segments,exit_registration='begin(3) only mode6 explicit admission in c17a6ae8; not complete joint registration'))
latest=json.loads((R/'out/t3173/latest.json').read_text())
report=dict(task='T3175',status='CURRENT_SOURCE_INVENTORY_FINAL_HOOKS_PENDING',source='c17a6ae8',modes=modes,joint_additional_streams=[waits,joint,exporter],epilogue=logs,transient_files=['me1-r0v3.cfg and .scene: fopen/read/fclose before capture; overlay config read/write closes on each operation'],bank_receipt=latest['receipt'],bank_scope='Actual three JSON writers; success and ENOSPC; HUD presented acknowledgement simulated. No full launcher/session bank.',blocking=['Additional joint producers not registered; expected count unresolved until exporter mode is fixed','No CP sample: segments no open attempt prevents count3 completion','Persistent session/overlay fds still open at C return','Final E3 hooks/HUD draw and final NRO bank not delivered'],note='Do not request console test or claim zero open files at return from this partial bank.')
(O/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print('Inventory ready for E4:',O/'inventory.json','FINAL_HOOKS_PENDING')
