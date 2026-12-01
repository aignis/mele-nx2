from pathlib import Path
import json,re,hashlib,importlib.util,collections
R=Path('/mnt/v/masseffect/me1-sw2/out');O=R/'vptest-corpus-inventory'
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
sites=json.loads((O/'sites.json').read_text()); fs={s['function'] for s in sites}; owners={}; extent={}
for source in set(s['source'] for s in sites):
 text=Path(source).read_text(); parts=list(re.finditer(r'^_fn_(0x[0-9a-f]+):\s*$',text,re.M))
 for i,m in enumerate(parts):
  if m[1] not in fs:continue
  pcs=re.findall(r'^\s*// (0x[0-9a-f]+):',text[m.end():parts[i+1].start() if i+1<len(parts) else len(text)],re.M)
  for pc in pcs: owners[int(pc,16)]=m[1]
# Historical raw local run logs only; never synthetic fixtures or derived static disassemblies.
bases=[p for p in R.iterdir() if p.is_dir() and (re.match(r'^run\d+$',p.name) or re.match(r'^t\d+-run',p.name))]
files=[]; hits=[]; labels=[]
for base in bases:
 for p in base.rglob('*'):
  if not p.is_file() or p.suffix not in ('.log','.partial','.txt'): continue
  if p.stat().st_size>30_000_000: continue
  data=p.read_text(errors='replace'); files.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
  for n,line in enumerate(data.splitlines(),1):
   # Explicit guest/caller fields only. host anchor_pc, vulkan vkpc and audio pcm excluded.
   for m in re.finditer(r'\b(guest_pc|caller_pc|caller|guest_function)=(0x[0-9a-fA-F]+)',line):
    value=int(m[2],16)
    if value in owners:
     hits.append(dict(path=str(p),line=n,field=m[1],value=hex(value),function=owners[value],site_exact=any(int(s['pc'],16)==value for s in sites),phase='indeterminate',text=line))
   if re.search(r'\b(Normandy|Joker)\b',line,re.I): labels.append(dict(path=str(p),line=n,text=line[:1200]))
# Decode actual capture; reports in fixtures/examples are explicitly excluded.
p=R/'profiler105-analysis/analyze.py';spec=importlib.util.spec_from_file_location('decoder',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
captures=[]
for base in bases:
 for p in base.rglob('guest-functions.bin'):
  report=m.analyze(p.read_bytes(),False)
  matched=[x for x in report['guest_addresses'] if x['guest_address'] in fs]
  captures.append(dict(path=str(p),sha256=sha(p),status=report['status'],records=report['committed_records'],denominators=report['denominators'],matches=matched,phase='indeterminate',limitations=report['limitations']))
result=dict(files=files,hits=hits,captures=captures,phase_labels=labels,phases={k:dict(executed_vptest_sites=[],status='indeterminate',reason='No direct site PC evidence with a trustworthy phase binding in this local evidence set; function entry/sample alone does not establish a VPTEST basic block executed.') for k in ['arranque','Normandy','Joker']},scope='Existing raw run logs from out/runNNN and out/tNNN-run*, bounded to text <=30 MB, plus real guest-functions.bin captures. No synthetic fixtures, no static reachability. Historical observations do not prove execution of candidate 131.',matching='Exact guest instruction-comment PC membership for caller/guest fields; sample function IDs exact. Caller proves historical function activity, not execution of every site or corruption.')
(O/'phase-evidence.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(files=len(files),hits=len(hits),functions=sorted(set(h['function'] for h in hits)),site_exact=sum(h['site_exact'] for h in hits),captures=[{k:v for k,v in c.items() if k not in ['limitations','denominators']} for c in captures]),indent=2))
