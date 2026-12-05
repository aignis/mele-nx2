"""Prepare autonomous composition constraints; never accept the negative bank as candidate PASS."""
import json,hashlib
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3522'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((R/'out/t3264/link-selection.json').read_text());names=['runtime_lift.o','lift_overlay.o','lift_session.o','lift_autobench.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o','r0v3_capture.o']
retained={p:h for p,h in base['selected']['switch'].items() if Path(p).name in names};assert len(retained)==8
receipt=dict(task='T3522',status='WAITING_SAFE_RENDERER_REPLACEMENT',base='out/t3264/link-selection.json',base_sha256=sha(R/'out/t3264/link-selection.json'),retained_autonomous_objects=retained,exact_baseline_inputs=json.loads((O/'source-identity.json').read_text()),bank=json.loads((O/'worker-bank.json').read_text()),interpretation='PASS detects unsafe ticket-only consumption; NOT candidate correctness PASS. Two queues and fake PM4/image; actual worker/ticket/callback/drain, no graphics claim.',blocked_gates=['E3 replacement sources/compile receipt and explicit producer closure guarantee not supplied','No per-image ASC completion/producer set in current baseline; final Vulkan barrier cannot cover unrecorded writes','Real image visibility and image owner lifetime after replacement not yet tested'],next='Keep global drain. Receive E3 replacement, run targeted positive/negative correctness gates, then compose exact F4 retaining all eight autonomous objects, link/check_nro and request review/ISA. No R0 graphical requirement.',credited_gain_ms=0,composed=False)
(O/'composition-plan.json').write_text(json.dumps(receipt,indent=2));print(receipt['status'],len(retained),'autonomous objects fixed')
