"""Check relocated probe words and record actual selected selector word."""
from pathlib import Path
import json,struct,hashlib
R=Path('V:/masseffect/me1-sw2/out/t2555-thor-c-emitter')
for mode in ['off','on']:
 d=R/mode;b=(d/'thor.elf').read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
 def word(v):
  for i in range(n):
   typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
   if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
  raise ValueError(v)
 m=json.loads((d/'thor-manifest.json').read_text());r=json.loads((d/'receipt.json').read_text())
 rows=m['application_probes']+m['task_probes']+[m['ret_probe']]
 for row in rows:assert word(int(row['host_pc'],16))==int(row['original'],16),row
 assert word(r['symbols']['t2548_enabled'])==int(mode=='on')
 s=json.loads((d/'symbols.json').read_text());s['t2548_enabled']=r['symbols']['t2548_enabled'];(d/'symbols.json').write_text(json.dumps(s))
 (d/'probe-check.json').write_text(json.dumps(dict(status='PASS',probes=len(rows),selector=int(mode=='on'),binary_sha256=hashlib.sha256(b).hexdigest()),indent=2))
print('PROBES_PASS')
