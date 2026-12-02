from pathlib import Path
import json
N=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201');b=json.loads((N/'tso-fallthrough-bank/verification.json').read_text());print(json.dumps({k:b[k] for k in ['artifact','functional_gate','primitive_trace_gate','relocation_gate','mutants','reproduce']},indent=2)[:6500]);v=json.loads((N/'tso-fallthrough-real-object/verification.json').read_text());print('validation',v['validation'])
