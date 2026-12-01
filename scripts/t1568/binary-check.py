from pathlib import Path
import json,re
O=Path(__file__).parent
s=json.loads((O/'sites.json').read_text())
def norm(x):
 x=x.split('//')[0]
 x=re.sub(r'#0x([0-9a-f]+)',lambda m:'#'+str(int(m[1],16)),x)
 return re.sub(r'\s+','',x)
results=[]
for row in s:
 if not row['pattern_v16_v17']:continue
 d=(O/(row['object']+'.dis')).read_text();i=d.index(row['binary_and_bic_pair']);fragment=d[i:]
 arm=[m[1] for m in re.finditer(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+([^\n]+)',fragment,re.M)][:15]
 a=row['assembly'];start=next(i for i,l in enumerate(a) if l.startswith('and v16.16b'))
 expected=a[start:start+15]
 assert list(map(norm,arm))==list(map(norm,expected)),row['pc']
 # Verify adjacent vector preservation in actual binary for the protected XMM cases.
 if row['preserved']:
  assert re.search(r'stp\s+q16, q17, \[sp, #-32\]!',d[max(0,i-100):i]),row['pc']
  assert re.search(r'ldp\s+q16, q17, \[sp\], #32',fragment[:2000]),row['pc']
 else:
  assert not re.search(r'stp\s+q16, q17, \[sp, #-32\]!',d[max(0,i-100):i]),row['pc']
 results.append(dict(function=row['function'],pc=row['pc'],core_instructions=15,match=True,preserved=row['preserved'],binary=arm))
(O/'binary-proof.json').write_text(json.dumps(results,indent=2)+'\n');print('PASS',len(results),'XMM complete lowering cores; adjacent preservation matches source')
