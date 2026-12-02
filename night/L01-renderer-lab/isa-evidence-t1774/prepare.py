"""T1774 read-only object ISA preparation. Never grants final executable PASS."""
import datetime, hashlib, json, subprocess, sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2')
O=R/'out/night-20261201/L01-renderer-lab'
E=O/'isa-evidence-t1774'
E.mkdir(exist_ok=True,parents=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''): h.update(b)
 return h.hexdigest()
def read(p): return json.loads(Path(p).read_text('utf-8-sig'))
def dump(p,v): Path(p).write_text(json.dumps(v,indent=2)+'\n')
def resolve(p): return Path(p) if p.startswith('/') else R/p
auditor=R/'out/isa-candidate-runner/templates/audit.py'
ctrl=read(R/'out/133-savedata-names-prepared/isa-final.json')
assert sha(auditor)==ctrl['hashes']['accredited_auditor_sha256']
recipe=R/'out/night-20261201/renderer-lab/blackbox/compose-recipe.json'
rec=read(recipe); sel=read(O/'selected-objects.json')
assert sel['renderer']==rec['objects'] and len(rec['objects'])==13
objects=[]
for x in sel['renderer']:
 p=resolve(x['object']); receipt=resolve(x['receipt'])
 assert sha(p)==x['sha256'] and sha(receipt)==x['receipt_sha256']
 objects.append((p,receipt,x['member']))
p=resolve(sel['overlay']['path']);receipt=resolve(sel['overlay_receipt']['path'])
overlay_current=(sha(p)==sel['overlay']['sha256'] and sha(receipt)==sel['overlay_receipt']['sha256'])
if overlay_current: objects.append((p,receipt,'lift_overlay.o'))
rows=[]
for p,receipt,name in objects:
 before=sha(p); rh=sha(receipt); output=E/(name+'.isa.json')
 subprocess.run([sys.executable,str(auditor),str(p),str(output)],check=True)
 scan=read(output)
 assert not scan['prohibited'] and not scan['observed_sme_sve']
 assert sha(p)==before and sha(receipt)==rh
 rows.append(dict(object=str(p),sha256=before,receipt=str(receipt),receipt_sha256=rh,decoded_words=scan['decoded_words'],scan_sha256=sha(output)))
command=read(O/'link-command.json')
baseline=read(R/'out/139-no-stack-dmb/base-133-manifest.json')
assert command['command'][:1+len(baseline['exact_link_template']['flags'])]==[baseline['exact_link_template']['gxx']]+baseline['exact_link_template']['flags']
assert not any('t1756' in a for a in command['command'])
result=dict(task='T1774',status='WAITING_FINAL_LINK_VERIFICATION',verdict='PENDING',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),recipe_sha256=sha(recipe),selected_objects_sha256=sha(O/'selected-objects.json'),link_command_sha256=sha(O/'link-command.json'),auditor_sha256=sha(auditor),objects=rows,overlay_selection_current=overlay_current,coverage=dict(objects=len(rows),decoded_words=sum(x['decoded_words'] for x in rows),final_executable=False),pending=['E2 verification.json with clean link/check_nro','Full final ELF disassembly and raw executable-section/segment coverage','Inherited SME readonly guard and unwinder verification','ELF to NRO executable binding','All modified selected objects bound to final linked sections, including overlay'],limits=['Object ISA only; no final PASS or upload approval','No renderer changes, compilation, link, FTP or repeated functional banks','Inherited source-object provenance remains outside this ISA preparation'])
dump(O/'isa.json',result)
dump(E/'preparation.json',result)
print('PREPARED',len(rows),'objects',result['coverage']['decoded_words'],'words; final PENDING')
