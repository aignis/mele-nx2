#!/usr/bin/env python3
"""Check three T171 replay directories produced by the same executable."""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);a=p.parse_args();b=a.evidence
recorded=json.loads((b/"comparison.json").read_text());exe_sha=hashlib.sha256((b/"replay").read_bytes()).hexdigest()
assert [x["case"] for x in recorded]==["baseline","hit","reject"]
assert all(x["rc"]==0 and x["exe_sha256"]==exe_sha for x in recorded)
rows=[]
for case in ['baseline','hit','reject']:
 d=b/case;s=(d/'run.log').read_text();rgba={x.name:{'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in d.glob('*.rgba')}
 assert len(rgba)==3 and all(x['bytes']==1920*1080*4 for x in rgba.values())
 shader=len(re.findall(r'CompileModule: Compiling ',s));graphics=len(re.findall(r'Compiling graphics pipeline',s));compute=len(re.findall(r'Compiling compute pipeline',s))
 rows.append(dict(case=case,guest_shader_translations=shader,graphics_compiles=graphics,compute_compiles=compute,package_reads=s.count('T235_PACKAGE hit='),rgba=rgba))
assert rows[0]['rgba']==rows[1]['rgba']==rows[2]['rgba']
assert rows[0]['rgba']['present-0.rgba']['sha256']=='d8c68af6adb13af02963f30f130005f80bf40292ff4d2749f33e4767e133240a'
assert rows[0]['guest_shader_translations']==rows[2]['guest_shader_translations']>0
assert rows[1]['guest_shader_translations']==0 and rows[1]['package_reads']>0
assert 'T235_PACKAGE rejected=compiler-serializer-abi fallback=translate' in (b/'reject/run.log').read_text()
result={'exe_sha256':hashlib.sha256((b/'replay').read_bytes()).hexdigest(),'cases':rows,'pass':True}
(b/'verified-comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
