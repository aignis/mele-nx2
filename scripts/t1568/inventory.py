from pathlib import Path
import json,re,hashlib,subprocess,collections
R=Path('/mnt/v/masseffect/me1-sw2'); O=R/'out/vptest-corpus-inventory'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=json.loads((R/'out/130-bounded-cpu/corpus-binding.json').read_text()); sites=[]; identities=[]; nf=0
for n,x in enumerate(b):
 p=Path(x['source']); s=p.read_text(); identities.append(dict(name=x['name'],source=str(p),source_sha256=sha(p),reference=x['reference'],reference_sha256=sha(x['reference'])))
 assert identities[-1]['source_sha256']==x['source_sha256'],str(p)
 assert identities[-1]['reference_sha256']==x['reference_sha256'],x['reference']
 fs=list(re.finditer(r'^(_fn_0x([0-9a-f]+)):\s*$',s,re.M)); nf+=len(fs)
 selected=[]
 for i,f in enumerate(fs):
  body=s[f.end():fs[i+1].start() if i+1<len(fs) else len(s)]
  insts=list(re.finditer(r'^\s*// (0x[0-9a-f]+): (.*)$',body,re.M))
  ymm=any(re.search(r'\bY(?:[0-9]|1[0-5])\b',m[2]) for m in insts)
  for j,m in enumerate(insts):
   if not re.search(r'\bVPTEST\b',m[2]): continue
   seq=body[m.end():insts[j+1].start() if j+1<len(insts) else len(body)].strip()
   asm=[l.strip() for l in seq.splitlines() if l.strip() and not l.strip().startswith(('//','L_fn_','.'))]
   pattern=bool(re.search(r'and v16\.16b,',seq) and re.search(r'bic v17\.16b,',seq))
   preserve=bool(re.search(r'stp q16, q17,',seq) and re.search(r'ldp q16, q17,',seq))
   row=dict(object=x['name'],source=str(p),function='0x'+f[2],pc=m[1],guest=m[2],width='YMM' if re.search(r'\bY\d+\b',m[2]) else 'XMM',uses_ymm=ymm,uses_ymm_status='inferred',uses_ymm_basis='all emitted guest instruction comments: Y0..Y15 operands; no per-function compiler metadata',pattern_v16_v17=pattern,preserved=preserve,unpreserved_pattern=pattern and not preserve,sequence=seq,assembly=asm)
   sites.append(row); selected.append(row)
 if selected:
  ds=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',x['reference']],text=True)
  (O/(x['name']+'.dis')).write_text(ds)
  # Match full lowering instruction sequence in the corresponding compiled function, not mnemonic alone.
  symbols=list(re.finditer(r'^([0-9a-f]+) <([^>]+)>:',ds,re.M))
  for row in selected:
   sym='_fn_'+row['function']; match=next((m for m in symbols if m[2]==sym),None)
   if match:
    end=next((m.start() for m in symbols if m.start()>match.start() and m[2].startswith('_fn_')),len(ds))
    frag=ds[match.end():end]
    norm=lambda z: re.sub(r'\s+','',z.lower()).replace('#0x','#')
    row['binary_and_bic_pairs']=[m.group(0) for m in re.finditer(r'^.*\band\s+v16\.16b[^\n]*\n[^\n]*\bbic\s+v17\.16b[^\n]*',frag,re.M)]
    row['binary_pattern_confirmed']=bool(row['binary_and_bic_pairs']) if row['pattern_v16_v17'] else None
   else: row['binary_pattern_confirmed']=False
 print(n+1,len(sites),flush=True) if (n+1)%100==0 else None
# Bind references to the effective 131 manifest, not just 130's baseline claims.
effective=json.loads((R/'out/131-work-prepared/identity-effective.json').read_text())['corpus']
assert len(effective)==len(b)
assert {Path(k).name:v for k,v in effective.items()}=={x['name']:x['reference_sha256'] for x in b}
for row in sites:
 peers=[z for z in sites if z['object']==row['object'] and z['function']==row['function'] and z['pattern_v16_v17']]
 if row['pattern_v16_v17']:
  assert len(row['binary_and_bic_pairs'])==len(peers),(row['function'],len(row['binary_and_bic_pairs']),len(peers))
  row['binary_and_bic_pair']=row['binary_and_bic_pairs'][peers.index(row)]
 row.pop('binary_and_bic_pairs',None)
summary=dict(objects=len(b),functions=nf,sites=len(sites),vptest_functions=len(set(s['function'] for s in sites)),width=dict(collections.Counter(s['width'] for s in sites)),uses_ymm_sites=dict(collections.Counter(str(s['uses_ymm']) for s in sites)),uses_ymm_functions=dict(collections.Counter(str(next(s['uses_ymm'] for s in sites if s['function']==fn)) for fn in set(s['function'] for s in sites))),uses_ymm_accredited_sites=0,uses_ymm_unknown_sites=0,unpreserved_pattern_functions=len(set(s['function'] for s in sites if s['unpreserved_pattern'])),uses_ymm_status=dict(collections.Counter(s['uses_ymm_status'] for s in sites)),unpreserved_pattern_sites=sum(s['unpreserved_pattern'] for s in sites),binary_pattern_confirmed=sum(s['binary_pattern_confirmed'] is True for s in sites),observable_game_corruption='not established; pattern and synthetic T1549 mismatch are distinct evidence',source_binding='CPU127 reference fields, not CPU130 object fields')
for name,data in [('sites.json',sites),('identities.json',identities),('summary.json',summary)]: (O/name).write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(summary,indent=2))
