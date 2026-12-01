from pathlib import Path
import json,re,collections,hashlib,time
O=Path('/mnt/v/masseffect/me1-sw2/out/9060-site-classification');P=O.parent/'127-cpu-jumptables/t1511/remaining-sites.json';rows=json.loads(P.read_text());counts=collections.Counter();records=[]
for row in rows:
 context=row['context'];op=context[-1][1];expr=op[4:];defs=[];limit=len(context)-1
 for idx in range(len(context)-2,-1,-1):
  pc,ins,*_=context[idx]
  m=re.match(r'(?:MOV|MOVSXD|LEA) ([A-Z0-9]+), (.*)',ins)
  if m and m[1]==expr:defs.append([pc,ins]);expr=m[2];limit=idx;break
 if 'forwarded' in row['reason']:kind='forwarded-register-callback'
 elif 'RIP' in expr:kind='fixed-memory-slot'
 elif '*' in expr:kind='indexed-memory-unproven'
 elif '[' in expr:
  base=re.search(r'\[([A-Z0-9]+)',expr);prior=[ins for pc,ins,*_ in context[:limit] if base and re.match(r'MOV '+base[1]+r', \[',ins)]
  kind='object-dispatch-shape' if prior else 'memory-pointer-slot'
 else:kind='indeterminate'
 counts[kind]+=1;records.append(dict(function=row['function'],jump=row['jump'],category=kind,confidence='shape-only',static_domain_proven=False,demonstrated_omitted_targets=0))
assert sum(counts.values())==9060
out=dict(stage='first counts from cached 32-instruction windows; full-function expansion pending',sites=9060,functions=len(set(r['function'] for r in rows)),counts=dict(counts),demonstrated_omitted_targets=0,unresolved_finite_target_domains=9060,input_sha256=hashlib.sha256(P.read_bytes()).hexdigest());(O/'first-counts.json').write_text(json.dumps(out,indent=2));(O/'first-sites.json').write_text(json.dumps(records,separators=(',',':')));print(json.dumps(out))
