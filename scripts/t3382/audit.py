"""T3379 ISA delta over sealed T3264/T3265; two input objects and retained executable contributions only."""
from pathlib import Path
import sys,json,hashlib,subprocess
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t3199'));import compare as comparator
from compare import sha
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3379';O=R/'out/t3382';B=Path('/tmp/me1-build/t3382');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
EXPECTED='1f6e1db99d90b1f135897878e1225e6c81ec47d70e0b49d10c1cf7c67f3a033f';AUDITOR=R/'out/133-savedata-names-isa/audit.py';assert sha(AUDITOR)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
base=comparator.baseline();chain=[]
for task in ['t3219','t3233','t3265']:
 vp=R/('out/'+task+'/verdict.json');v=json.loads(vp.read_text());assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
 for f in v['artifacts']:assert sha(f['path'])==f['sha256']
 dp=R/('out/'+task+'/delta.json');assert sha(dp)==v['delta_sha256'];delta=json.loads(dp.read_text())
 if chain:assert v['parent_isa_verdict_sha256']==chain[-1]['sha256']
 for row in v['audited']:
  for key in ['input_proof','linked_proof']:
   proof=row.get(key)
   if proof:assert sha(proof['report'])==proof['sha256']
 for path in delta['removed']:base.pop(path)
 for row in delta['changed']:base[row['input']]=row['after']
 chain.append(dict(task=task,sha256=sha(vp),delta_sha256=sha(dp),nro_sha256=v['nro_sha256']))
parent=v;assert parent['nro_sha256']=='92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f'
comparator.baseline=lambda:dict(base)
delivery=json.loads((C/'delivery.json').read_text());artifacts=delivery['files']
for row in artifacts:assert sha(row['path'])==row['sha256']
assert sha(C/'T3379-N11-ME1.nro')==EXPECTED and 'RESULT: PASS'in(C/'check_nro.log').read_text()
delta=comparator.compare(C/'switch.map');assert not delta['unmapped_changed'];assert len(delta['changed'])==len(delta['removed'])==2
expected_paths={r['new']for r in delivery['changed_inputs']};assert {r['input']for r in delta['changed']}==expected_paths
assert set(delta['removed'])=={r['old']for r in delivery['changed_inputs']}
(O/'delta.json').write_text(json.dumps(delta,indent=2)+'\n')
stubs=[l.strip()for l in(C/'switch.map').read_text().splitlines()if 'linker stubs'in l or 'veneer'in l.lower()];assert stubs==['LOAD linker stubs']
binary,_,_,ph=read(C/'switch-nx2.elf');audited=[]
def isa(path,out):
 p=subprocess.run(['python3',str(AUDITOR),str(path),str(out)],capture_output=True,text=True);out.with_suffix('.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 r=json.loads(out.read_text());assert not r['prohibited']and not r['observed_sme_sve'];return dict(report=str(out),sha256=sha(out),decoded_words=r['decoded_words'])
for i,row in enumerate(delta['changed']):
 path=Path(row['physical']);assert sha(path)==row['after'];input_proof=isa(path,O/f'{i}-input.json');raw,sections,_,_=read(path);patched=bytearray(raw);used=[]
 for span in delta['relocated_contributions']:
  if span['input']!=row['input']:continue
  section=sections.get(span['section'])
  if section is None:assert not span['section'].startswith(('.text','.init','.fini'));continue
  if not section[2]&4:continue
  address,size=span['address'],span['bytes'];assert size==section[5]
  segment=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=address and address+size<=p[3]+p[5]);code=binary[segment[2]+address-segment[3]:segment[2]+address-segment[3]+size];assert len(code)==size;patched[section[4]:section[4]+size]=code;used.append(span)
 assert used
 linked=B/f'{i}-linked.o';linked.write_bytes(patched);linked_proof=isa(linked,O/f'{i}-linked.json');audited.append(dict(input=row['input'],input_sha256=row['after'],input_proof=input_proof,linked_proof=linked_proof,spans=used,linked_container_sha256=sha(linked)));print('PASS',path.name,'executable contributions',len(used),flush=True)
for row in artifacts:assert sha(row['path'])==row['sha256']
for row in delta['changed']:assert sha(row['physical'])==row['after']
result=dict(task='T3382',status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA',nro_sha256=EXPECTED,artifacts=artifacts,reference_chain=chain,parent_nro_sha256=parent['nro_sha256'],parent_isa_verdict_sha256=chain[-1]['sha256'],delta_sha256=sha(O/'delta.json'),auditor_sha256=sha(AUDITOR),changed_inputs=2,removed_inputs=delta['removed'],unchanged_loads=delta['candidate_inputs']-2,audited=audited,linker_stubs=stubs,upload_allowed=False,limits=['Only two substituted inputs and their retained relocated executable sections audited anew; unchanged LOAD bytes inherit T3265 ISA.','PARTIAL_DIAGNOSTIC provenance retained; no recompilation or candidate modification.','IME, eight Thor pairs and independent review remain separate gates; no upload approval.'])
(O/'verdict.json').write_text(json.dumps(result,indent=2)+'\n');(O/'receipt.json').write_text(json.dumps(dict(task='T3382',status=result['status'],nro_sha256=EXPECTED,verdict_sha256=sha(O/'verdict.json'),changed_inputs=2,executable_contributions=sum(len(r['spans'])for r in audited),unchanged_loads=result['unchanged_loads'],artifacts=artifacts),indent=2)+'\n');print('FINAL PASS',sum(len(r['spans'])for r in audited),'executable contributions; unchanged',result['unchanged_loads'])
