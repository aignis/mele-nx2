"""Resume three consumers after normalizing the identical forced guest header."""
import pathlib,json,hashlib
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2162-mapped-ranges');R=O/'source'
recipe=json.loads((O/'recipe.json').read_text());sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
external='/home/icasula/e2-t72-all-in-one/out/t72/library/tree/t8_guest_memory.h'
frozen=str(R/'renderer/base133/layers/02/t8_guest_memory.h')
assert sha(external)==sha(frozen)=='a872a75b814d3313946e7f52de0e4c885a4375cf248635e3e9a5c319c879541b'
for u in recipe['units']:u['command']=[frozen if a==external else a for a in u['command']]
(O/'recipe.json').write_text(json.dumps(recipe,indent=2))
target=O/'backend.cpp.o';rec=O/'backend.cpp.o.receipt.json';receipt=json.loads(rec.read_text())
assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
source=R/'renderer/base133/layers/01/backend.cpp'
saved=[dict(member='backend.cpp.o',path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),source=str(source),source_sha256=sha(source))]
recipe['units']=[u for u in recipe['units'] if u['unit']!='backend.cpp.o']
(O/'resume-recipe.json').write_text(json.dumps(recipe,indent=2))
p=pathlib.Path(__file__).resolve().parents[1]/'t2040/build.py'
s=p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page','t2162-mapped-ranges').replace('/tmp/me1-build/t2040','/tmp/me1-build/t2162').replace("task='T2040'","task='T2162'").replace("(O/'recipe.json')","(O/'resume-recipe.json')").replace('rows=[]','rows=saved.copy()')
s='\n'.join(line for line in s.splitlines() if not line.startswith("subprocess.run(['python3',str(R/'scripts/t2040/bank.py')"))
exec(compile(s,str(p),'exec'))
