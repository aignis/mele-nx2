"""Compare actual import captures from production ARM and C++ ingress."""
import argparse,json
from pathlib import Path
# These fields are guest GPRs, RSP, FS and XMM0..7. Exclude host LR/base,
# reserved slots; resume PC is captured independently from guest memory.
FIELDS=tuple(range(8))+tuple(range(10,19))+tuple(range(22,38))
def observable(row):
 return {k:row[k] for k in ('event','pc','resume','value','fp_set','fp_bits')}|{'args':{str(i):row['args'][i] for i in FIELDS}}
def compare(reference,candidate):
 a=[observable(json.loads(s)) for s in Path(reference).read_text().splitlines()]
 b=[observable(json.loads(s)) for s in Path(candidate).read_text().splitlines()]
 for i in range(max(len(a),len(b))):
  x=a[i] if i<len(a) else None;y=b[i] if i<len(b) else None
  if x!=y:return {'status':'DIVERGENCE','event_index':i,'reference':x,'candidate':y}
 if not a:return {'status':'NO_EVIDENCE','events':0}
 return {'status':'MATCH','events':len(a)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference');p.add_argument('candidate');a=p.parse_args()
 r=compare(a.reference,a.candidate);print(json.dumps(r));raise SystemExit(0 if r['status']=='MATCH' else 1)
