from pathlib import Path
import json,re,hashlib,collections
O=Path(__file__).resolve().parent.parent
base=json.loads((O.parent/'130-safe-flags/tests/inventory.json').read_text())
counts=collections.Counter();forms=collections.Counter();sites=collections.defaultdict(list);inputs=[]
R=Path('/mnt/c/src/PS4Recomp-t1540/pkg/lifter')
s=(R/'arm64_soft_flags.go').read_text();s=s[s.index('func checkSoftFlags'):];admitted=set(re.findall(r'x86asm\.([A-Z][A-Z0-9]+)',s))
c=(R/'arm64_lifter.go').read_text();c=c[c.index('func x86CondIndex'):c.index('// condFor')];admitted.update(re.findall(r'x86asm\.([A-Z][A-Z0-9]+)',c))
for row in base['files']:
 p=Path(row['file']);h=hashlib.sha256();owner=None
 for line in p.open('rb'):
  h.update(line)
  if b'// 0x' not in line and not line.startswith(b'_fn_'):continue
  f=re.match(rb'_fn_0x([0-9a-f]+):',line)
  if f:owner='0x'+f[1].decode()
  m=re.search(rb'// 0x([0-9a-f]+): (.*)',line)
  if not m:continue
  text=m[2];words=text.split();prefix=[]
  while words:
   w=words[0]
   if w in [b'Prefix(0xc5)',b'Prefix(0xc4)',b'Prefix(0x62)']:
    # x86asm prints raw VEX/EVEX bytes using legacy prefix names, e.g.
    # C5 F0 becomes Prefix(0xc5) LOCK. That LOCK is VEX payload, not F0.
    size={b'Prefix(0xc5)':2,b'Prefix(0xc4)':3,b'Prefix(0x62)':4}[w];words=words[size:];continue
   if w in [b'LOCK',b'REP',b'REPE',b'REPNE',b'REPN',b'DATA16',b'ADDR32',b'CS',b'DS',b'ES',b'SS',b'FS',b'GS'] or w.startswith((b'Prefix(',b'REX.')):
    prefix.append(words.pop(0).decode());continue
   break
  if not words:continue
  op=words[0].decode();key=('LOCK ' if 'LOCK' in prefix else '')+op;counts[key]+=1
  form='memory' if b'[' in text else 'register/immediate';forms[key+' '+form]+=1
  if len(sites[key])<4:sites[key].append(dict(file=str(p),owner=owner,pc='0x'+m[1].decode(),instruction=m[2].decode()))
 assert h.hexdigest()==row['sha256'],str(p)+' changed since pinned 127 inventory'
 inputs.append(dict(path=str(p),sha256=h.hexdigest()))
remaining=[dict(family=k,count=v,examples=sites[k]) for k,v in counts.most_common() if k.startswith('LOCK ') or k not in admitted]
(O/'remaining-families.json').write_text(json.dumps(dict(scope='Pinned effective 127 static decoded comments; strips VEX and lock/repeat prefix text. No dynamic reachability or per-form global certificate.',inputs=inputs,instructions=sum(counts.values()),admitted_opcodes=sorted(admitted),counts=counts,forms=forms,remaining=remaining),indent=2))
print('Remaining dominant:',[(r['family'],r['count']) for r in remaining[:15]],flush=True)
