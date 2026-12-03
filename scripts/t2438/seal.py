"""Seal stable T2438 artifacts and exact delta for independent review/final ISA."""
from pathlib import Path
import hashlib,json,datetime,ast
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');L=R/'out/t2438-f4-thor';S=R/'out/t2438-f4-switch';O=R/'out/t2438'
O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
sw=read(S/'identity.json')['inputs'];linux=read(L/'identity.json')['selected']['thor']
def byname(d):return {Path(p).name:(p,h) for p,h in d.items()}
deltas={}
for target,new,old in [('switch',sw,read(R/'out/t2425-switch-prepared/identity.json')['inputs']),('linux',linux,read(R/'out/t2425-f4-thor/identity.json')['selected']['thor'])]:
 a,b=byname(new),byname(old);assert a.keys()==b.keys();assert [k for k in a if a[k]!=b[k]]==['code_124.o']
 for p,h in new.items():assert sha(p)==h
 deltas[target]=dict(changed=['code_124.o'],preserved=len(old)-1,total=len(new))
assert byname(sw)['code_124.o']==byname(linux)['code_124.o']
isa=R/'out/t2422-f4-object-isa';meta=read(W/'metadata/tasks/T2422/verification.json');assert sha(isa/'verification.json')==meta['verification_sha256']
v=read(isa/'verification.json');assert sha(isa/'effective-inputs.json')==v['effective_inventory_sha256']
a,b=byname(read(isa/'effective-inputs.json')['inputs']),byname(sw);assert a.keys()==b.keys();assert [k for k in a if a[k]!=b[k]]==['code_124.o']
q=read(R/'out/t2438-qemu/verification.json');assert q['status']=='PASS_FRESH_AUDIO_QEMU_NATIVE'
# Preserve independent directed gates and exact object binding for unchanged worker/counter deltas.
inherited={}
for task,member in [('T2407','code_369.o'),('T2416','code_139.o')]:
 receipt=W/('metadata/tasks/'+task+'/verification.json');x=read(receipt);assert byname(sw)[member][1]==x['object'];inherited[task]=dict(receipt_sha256=sha(receipt),selected_object_sha256=x['object'],bank=x['bank_summary'])
ring=read(W/'metadata/tasks/T2390/objects.json');selected=byname(sw);kept=[]
for row in ring['rows']:
 if selected[row['name']][1]==row['object_sha256']:kept.append(row['name'])
# Later code_139/code_369 deltas have their own directed receipts.
inherited['T2390']=dict(objects_retained=len(kept),superseded=[row['name'] for row in ring['rows'] if row['name'] not in kept],QEMU=read(W/'metadata/tasks/T2390/audit.json')['QEMU'],receipt_sha256=sha(W/'metadata/tasks/T2390/audit.json'))
sv=read(S/'verification.json');lv=read(L/'verification.json');assert sv['dispatch']['elf_sha256']==sha(S/'switch-nx2.elf') and sv['dispatch']['map_sha256']==sha(S/'switch.map');assert sv['check_nro']=='PASS_STRUCTURAL';assert sv['dispatch']['status']=='PASS_DISPATCH_TLS_FINAL_RESOLUTION_ONLY'
prep=read(R/'out/t2438-thor2/preparation.json');assert prep['identities']['candidate']['sha256']==sha(L/'thor.elf')
for p in (W/'scripts/t2438').glob('*.py'):ast.parse(p.read_text())
artifacts={str(p.relative_to(R)):dict(bytes=p.stat().st_size,sha256=sha(p)) for d,files in [(L,['thor.elf','thor.map','identity.json','probe-proof.json','thor-manifest.json']),(S,['F4-ME1.nro','switch.elf','switch-nx2.elf','switch.map','identity.json','link-command.json','dispatch-final.json','verification.json']),(R/'out/t2438-qemu',['verification.json']),(R/'out/t2438-thor2',['preparation.json'])] for p in [d/n for n in files]}
tools={str(p.relative_to(W)):sha(p) for p in [*(W/'scripts/t2438').glob('*.py'),W/'scripts/t2431/check.py']}
x=dict(tools_sha256=tools,task='T2438',status='STABLE_CANDIDATE_REVIEW_AND_FINAL_ISA_PENDING',audio_commit='e4718e092e99d96d4dc4cf4a8f36805e106c20e1',audio_row=0,review_receipts_commit='b6b23d9ffbb9c6f870f3dd22e98a8908b6d6b732',delta=deltas,ISA_objects='T2422 input hashes unchanged except code_124 covered by T2423; dispatch T2431 final resolution PASS; full final ISA binding pending',QEMU=q,inherited_QEMU=inherited,check_nro='PASS_STRUCTURAL',dispatch=sv['dispatch'],artifacts=artifacts,thor2_preparation='out/t2438-thor2',limits=['Single review and final ISA required before delivery','No Thor game run, physical weak-memory proof or performance acceptance','Inherited source-to-object provenance gaps unchanged; no global provenance PASS','No collector dependency, Thor or FTP access'])
save(O/'delivery.json',x);save(W/'metadata/tasks/T2438/receipt.json',x);print('STABLE_CANDIDATE_REVIEW_AND_FINAL_ISA_PENDING')
