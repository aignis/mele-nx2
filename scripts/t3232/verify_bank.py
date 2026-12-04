"""Validate concurrent original rows under the final candidate identity."""
from pathlib import Path
W=Path(__file__).resolve().parents[2]
s=(W/'scripts/t3227/read.py').read_text().replace('out/t3227','out/t3232/bank');s=s.replace("exec(compile(s,'joined-session-read','exec'))","s=s.replace('out/t3216/T3158-T3216-ME1.nro','out/t3232/T3158-T3232-ME1.nro');exec(compile(s,'joined-session-read','exec'))")
exec(compile(s,'final-concurrent-read','exec'),dict(__file__=str(W/'scripts/t3227/read.py'),__name__='__main__'))
import json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3232';sel=json.loads((O/'link-selection.json').read_text());proof=json.loads((O/'compiled-collector-check.json').read_text());assert proof['match'] and proof['required_API_and_four_cuts'];summary=dict(status='PASS_JOINED_BANK_AND_FRAME_IO_FAILURE',candidate_sha256='6aa0dcba25e0b43d13c5fc94bda47e8355467a3472d1f1ed43674b5450fcb0e3',joined=str(O/'bank/result.json'),workers=str(O/'bank/worker-result.json'),fault=str(O/'failure-result.json'),selected_collector_source_matches=True,scope='Actual producer modules under QEMU; main CPU and SDK/scene/GPU mocked, worker CPU observed. No full NRO/Horizon session claim.');(O/'bank-result.json').write_text(json.dumps(summary,indent=2));print('PASS selected collector source parity, binding_role, lifetime_result, C0..C3 and 8-stream IO')

