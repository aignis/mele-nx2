"""Synthetic identity envelope over original T3161 rows; final hooks pending."""
import copy,json
from pathlib import Path
import read as m
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3168';O.mkdir(exist_ok=True)
nro=R/'out/t2643/F4-V1-T2592-ME1.nro'
with nro.open('rb') as f:h=f.read(0x60)
build=h[0x40:0x50].hex();run='a'*32;mark=dict(tramo=1,timestamp_ns=123456789)
original=Path(json.loads((R/'out/t3161-joint/result.json').read_text())['trace'])
raw=[json.loads(l) for l in original.read_text().splitlines()]
identity=dict(kind='identity',schema=1,build=build,run=run,marker=mark,capture=99,generation=1)
session=O/'synthetic-session.log';session.write_text('RUN_BEGIN build='+build+' run='+run+'\n')
overlay=O/'synthetic-overlay.log';overlay.write_text('OVERLAY MARK tramo=1 ts=123456789\n')
trace=O/'synthetic-joint.jsonl'
def write(rows):trace.write_text(''.join(json.dumps(r)+'\n' for r in rows))
write([identity]+raw)
spec=dict(nro=str(nro),nro_sha256='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632',run=run,marker=mark,capture=99,generation=1,session_log=str(session),overlay_log=str(overlay),joint_trace=str(trace))
r=m.read(spec);assert r['identity_verified'] and len(r['intervals'])==1 and not r['joint_session_eligible']
(O/'synthetic-result.json').write_text(json.dumps(r,indent=2)+'\n')
checks=[]
def reject(label,rows):
    write(rows)
    try:m.read(spec)
    except (ValueError,KeyError,TypeError) as e:checks.append(dict(case=label,reason=str(e)));return
    raise AssertionError(label)
reject('same NRO other run',[dict(identity,run='b'*32)]+raw)
reject('same run other generation',[dict(identity,generation=2)]+[{**r,**({'generation':2} if 'generation' in r else {})} for r in raw])
changed=copy.deepcopy(raw);changed[1]['generation']=2
reject('foreign-generation-row',[identity]+changed)
reject('different-mark',[dict(identity,marker=dict(tramo=1,timestamp_ns=123456790))]+raw)
reject('different-capture',[dict(identity,capture=100)]+raw)
reject('legacy-producer-no-identity',raw)
write([identity]+raw)
(O/'synthetic-spec.json').write_text(json.dumps(spec,indent=2)+'\n')
(O/'receipt.json').write_text(json.dumps(dict(task='T3168',status='SYNTHETIC_BINDING_PASS_FINAL_PRODUCER_PENDING',original_trace=str(original),original_trace_sha256=m.sha(original),envelope='proposed identity record; synthetic session/run/mark; not final producer evidence',checks=checks,final_producer_required=True,final_session_bank_pass=False),indent=2)+'\n')
print('PASS identity binding and six cross-file rejection cases; final producer pending')
