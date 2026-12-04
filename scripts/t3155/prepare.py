"""Freeze accepted control inputs and enumerate pre-link joint-capture requirements."""
import hashlib,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3155';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
i=R/'out/t2643/identity.json';b=json.loads(i.read_text());selected=b['selected']['switch']
for p,h in selected.items():assert sha(p)==h,p
nro=R/'out/t2643/F4-V1-T2592-ME1.nro'
assert sha(nro)=='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
requirements=[
 dict(field='single_mark_identity',available='OVERLAY MARK tramo/ts',missing='Persist common build/run, mark timestamp and capture generation in each stream; prove single trigger and closure'),
 dict(field='CP_CPU_and_wall',available='segments schema1 generation/ticket/task/frame/CPU/wall/global; cpu schema1 packet samples',missing='Cross-stream generation identity and per-frame cuts; preserve ticket0 and partial/cross-frame unknowns'),
 dict(field='packets_draws_state_changes',available='profile schema2 frames and ticket_counts; rows keyed ticket/frame/route/opcode',missing='mode6 skips r0p_select; verify counts/ticket binding and nonzero opcode wall coverage in chosen joint mode'),
 dict(field='present_waits',available='present trace schema1 and T3150 pending coherent publication',missing='Published generation/prefix mapping to the same three CP frames and tickets; no subtraction from CP wall'),
 dict(field='main_thread',available='SAMPLER cpu_main_ms at ~5 s cadence',missing='Main CPU and wall deltas on same frame cuts; aggregate windows cannot be assigned to three capture frames'),
 dict(field='session',available='control NRO SHA and telemetry clock validation',missing='Verified scene/save/camera/settings/diagnostic state and actual producer receipt'),
 dict(field='visible_status',available='T3147 pending producer',missing='Final candidate bank image showing state with menu closed (#856)'),
]
result=dict(task='T3155',status='PREPARED_NOT_LINKABLE',control_nro=str(nro),control_sha256=sha(nro),identity_sha256=sha(i),selected=selected,command=b['commands']['switch'],requirements=requirements,protocol=dict(scene='Normandy; same accepted save and camera; physical confirmation required',clocks_mhz=dict(cpu=998,gpu=1007,emc=3200),diagnostic='joint diagnostic capture; record actual ON/OFF and all probe configurations; not an OFF performance comparison',marks=1),dependencies=['T3147 visible CP status producer','T3150 coherent published wait-prefix producer','Investigator CP breakdown and chosen joint mode'],composition_rule='Replace only producer-declared objects against exact control, never merge alternate ancestry. No link until missing fields and exact object handoffs are resolved.')
(O/'prelink.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS accepted control',len(selected),'inputs; PREPARED_NOT_LINKABLE; seven explicit requirements')
