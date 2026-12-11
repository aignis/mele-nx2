"""Verify final manual-admission and segment lifecycle call paths."""
from pathlib import Path
import subprocess,json,hashlib,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3125';E=O/'switch-nx2.elf';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';parts={}
for name in ['lift_overlay_runtime_input','lift_r0v3_ack_status','lift_r0v3_poll_capture','lift_r0v3_arm','lift_vc_present','r0v3_begin','r0v3_close','r0seg_begin','r0seg_switch','r0seg_frame','r0seg_end']:
 parts[name]=subprocess.check_output([objdump,'-d','--disassemble='+name,str(E)],text=True)
(O/'lifecycle.dis').write_text('\n'.join(parts.values()))
checks={
 'mark_to_admission_request':bool(re.search(r'bl\s+[0-9a-f]+ <lift_r0v3_ack_status>',parts['lift_overlay_runtime_input'])),
 'presentation_polls_request':'<lift_r0v3_poll_capture>' in parts['lift_vc_present'],
 'poll_to_arm':'<lift_r0v3_arm>' in parts['lift_r0v3_poll_capture'],
 'arm_to_capture_begin':'<r0v3_begin>' in parts['lift_r0v3_arm'],
 'capture_to_segments_begin':'<r0seg_begin>' in parts['r0v3_begin'],
 'segment_begin_has_manual_gate':bool(re.search(r'cmp|cbnz|cbz',parts['r0seg_begin'])),
 'segments_end_retained':'<r0seg_end>:' in parts['r0seg_end'],
 'segments_frame_retained':'<r0seg_frame>:' in parts['r0seg_frame'],
 'segments_switch_retained':'<r0seg_switch>:' in parts['r0seg_switch'],
}
# Check all callers of r0seg lifecycle in the final capture object code by restricted symbol disassembly.
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(E)],text=True)
callers=[l.split()[-1] for l in nm.splitlines() if len(l.split())>=3 and l.split()[-2] in ['t','T','W','w'] and ('r0v3' in l.split()[-1] or 'Writer' in l.split()[-1])]
extra=''.join(subprocess.check_output([objdump,'-d','--disassemble='+n,str(E)],text=True) for n in callers)
(O/'capture-paths.dis').write_text(extra)
checks['capture_closes_segments']=bool(re.search(r'\b(?:bl|b)\s+[0-9a-f]+ <r0seg_end>',extra))
checks['frame_cuts_segments']=bool(re.search(r'\b(?:bl|b)\s+[0-9a-f]+ <r0seg_frame>',extra))
(O/'lifecycle.json').write_text(json.dumps(checks,indent=2));assert all(checks.values()),checks
v=json.loads((O/'verification.json').read_text());i=json.loads((O/'identity.json').read_text());d=json.loads((O/'delta.json').read_text())
r=dict(task='T3125',status='LINK_QEMU_CHECK_NRO_LIFECYCLE_PASS_REVIEW_ISA_PENDING',commit=i['commit'],base='out/t3084/identity.json',producer='d8dbf9b855251d6f257b1ab73c219ca0e25c6d51',objects=d['rows'],checks=checks,qemu='out/t3125/qemu-reused.json',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [E,O/'switch.elf',O/'switch.map',O/'T3125-manual-ticket-cpu.nro']},coverage='PARTIAL_DIAGNOSTIC; inherited retained by hash only',limits=['Independent review and incremental relocated ISA pending','No FTP or physical timing/SVC permission validation'])
(O/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r['artifacts'],indent=2))

