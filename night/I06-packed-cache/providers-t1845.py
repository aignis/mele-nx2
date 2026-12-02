from pathlib import Path
import json,re,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache'
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
v=json.loads((O/'verification.json').read_text());data,secs,syms,_=ns['read'](R/v['artifacts']['elf_final']['path'])
mp=(R/v['artifacts']['map']['path']).read_text();lines=mp.splitlines();names=['__wrap_nvIoctl','__wrap_nvIoctl2','__wrap_pthread_create','threadCreate','threadStart']+[k for k in syms if '_GLOBAL__sub_I' in k]
contexts={}
for name in names:
 pattern=re.compile(r'\b'+re.escape(name)+r'$');found=[i for i,line in enumerate(lines) if pattern.search(line.strip())]
 contexts[name]=[lines[max(0,i-3):i+1] for i in found]
 if not found:
  # Local constructor names can be absent in ld map: resolve containing input section by VA.
  address=syms[name][3]; matches=[]
  for i,line in enumerate(lines):
   m=re.search(r'^\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+\.(?:o|a).*)$',line)
   if m and int(m[1],16)<=address<int(m[1],16)+int(m[2],16):matches.append(lines[max(0,i-1):i+1])
  contexts[name]=dict(symbol_address=hex(address),containing_inputs=matches)
  assert matches,name
# Archive/provider excerpts for TLS input sections.
tls=[]
for i,line in enumerate(lines):
 if line.startswith(' .tdata') or line.startswith(' .tbss'):tls.append(lines[i:i+3])
dossier=json.loads((O/'startup-dossier.json').read_text());dossier['provider_evidence']='provider-map.json'
(O/'provider-map.json').write_text(json.dumps(dict(status='READY_FOR_REVIEW',map_sha256=v['artifacts']['map']['sha256'],symbols=contexts,tls_inputs=tls),indent=2))
(O/'startup-dossier.json').write_text(json.dumps(dossier,indent=2))
# Recheck effective staged objects and frozen inputs after link; no compiler used.
pre=json.loads((O/'preflight.json').read_text());frozen=json.loads((O/'frozen-inputs.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for row in frozen:assert sha(row['path'])==row['sha256'],row['path']
for row in frozen:
 p=Path(row['path']); dest='bare_dispatch_guest.o' if p.name=='ON.o' else p.name
 if p.suffix=='.o' and not p.name.startswith('code_'):
  expected=pre['substitution'][0]['after']['sha256'] if dest=='bare_dispatch_guest.o' else row['sha256']
  assert sha(Path('/tmp/me1-build/t1845-I06')/dest)==expected
v['checks']['frozen_and_staged_postlink_recheck']='PASS';v['checks']['selected_receipt_sha256']=json.loads((R/'out/night-20261201/packed-cache-asm/ON.receipt.json').read_text())['object']['sha256']
(O/'verification.json').write_text(json.dumps(v,indent=2))
print('PROVIDERS_AND_POSTLINK_HASHES_PASS')
