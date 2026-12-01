import json, hashlib, datetime
from pathlib import Path
root=Path('/mnt/v/masseffect/me1-sw2')
a=root/'out/128d-crash-ab-prepared/A'
e=a/'isa-evidence'
v=json.loads((a/'verification.json').read_text())
m=json.loads((a/'provenance-manifest.json').read_text())['linked_objects']
control=json.loads((root/'out/128b-on133-driver-profile-prepared/receipt.json').read_text())
identity=json.loads((a/'identity-comparison.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
entries=[]
for name, item in sorted(m.items()):
 if name.startswith('corpus/'):
  base=control['corpus_hashes'].get(name.split('/',1)[1])
 elif name.startswith('member/'):
  base=identity['archive_members_before'].get(name.split('/',1)[1])
 elif name.startswith('archive/'):
  base=control['effective_archives'].get(name.split('/',1)[1])
 else:
  base=control['runtime'].get(name)
 p=Path(item['path'])
 actual=sha(p) if p.is_file() else None
 selected=item['selected_sha256']
 relation='UNCHANGED' if base==selected else 'CHANGED'
 entries.append({'name':name,'path':str(p),'control_sha256':base,'selected_sha256':selected,'actual_sha256':actual,'relation_to_control':relation,'actual_matches_selected':actual==selected})
(e/'input-hashes.json').write_text(json.dumps({'control':'out/128b-on133-driver-profile-prepared/receipt.json','control_verdict':'out/128b-on133-driver-profile-prepared/isa-final.json','linked_object_count':len(entries),'objects':entries},indent=2)+'\n')
full=json.loads((e/'full-elf.json').read_text())
changed_a=json.loads((e/'lift_session.o.json').read_text())
changed_b=json.loads((e/'buffer_cache.o.json').read_text())
control_isa=json.loads((root/'out/128b-on133-driver-profile-prepared/isa-final.json').read_text())
# Verify the 20 conditional instructions are the same instruction text as the audited control.
bfull=json.loads((root/'out/128d-crash-ab-prepared/B/isa-evidence/full-elf.json').read_text())
def normalized(obs):
 return [(fn, line.split(':',1)[1].strip()) for fn,line in obs]
sme_matches=normalized(full.get('observed_sme_sve',[]))==normalized(bfull.get('observed_sme_sve',[]))
artifact_hashes={}
for name,art in v['artifacts'].items():
 p=root/art['path']
 actual=sha(p)
 artifact_hashes[name]={'path':art['path'],'declared_sha256':art['sha256'],'initial_sha256':art['sha256'],'final_sha256':actual,'matches_initial':actual==art['sha256'],'bytes':p.stat().st_size}
unchanged=sum(x['relation_to_control']=='UNCHANGED' for x in entries)
changed=[x for x in entries if x['relation_to_control']=='CHANGED']
all_inputs_ok=len(entries)==732 and all(x['actual_matches_selected'] for x in entries) and len(changed)==2
candidate_stable=all(x['matches_initial'] for x in artifact_hashes.values())
prohibited=full['prohibited']+changed_a['prohibited']+changed_b['prohibited']
verdict='PASS_ISA_ONLY' if all_inputs_ok and candidate_stable and not prohibited and sme_matches else 'FAIL'
report={
 'task':'T1700 (ISA incremental A)',
 'status':verdict,'verdict':verdict,
 'method':{
  'auditor':'out/128b-on133-driver-profile-isa/audit.py (same accepted full llvm-objdump -d auditor)',
  'auditor_sha256':sha(e/'audit.py'),
  'auditor_copy':'out/128d-crash-ab-prepared/A/isa-evidence/audit.py',
  'scope':'FULL_ELF_PLUS_CHANGED_OBJECTS',
  'procedure':'Full unfiltered ELF disassembly; separately audit both identity-diff objects; hash every selected linked object and compare to audited 128b control; recheck candidate artifact hashes.',
  'changed_identity_basis':'out/128d-crash-ab-prepared/A/identity-comparison.json',
  'control':'out/128b-on133-driver-profile-prepared/isa-final.json',
  'control_status':control_isa['status'],
  'control_receipt_sha256':sha(root/'out/128b-on133-driver-profile-prepared/receipt.json')
 },
 'changed_objects':[
  {'name':'lift_session.o','path':'out/128c-crash-ab/A/lift_session.o','sha256':m['lift_session.o']['selected_sha256'],'decoded_words':changed_a.get('decoded_words'),'prohibited':len(changed_a.get('prohibited',[])),'audit':'out/128d-crash-ab-prepared/A/isa-evidence/lift_session.o.json'},
  {'name':'src__video_core__buffer_cache__buffer_cache.cpp.o','path':'out/128c-crash-ab/A/buffer_cache.o','sha256':m['member/src__video_core__buffer_cache__buffer_cache.cpp.o']['selected_sha256'],'decoded_words':changed_b.get('decoded_words'),'prohibited':len(changed_b.get('prohibited',[])),'audit':'out/128d-crash-ab-prepared/A/isa-evidence/buffer_cache.o.json'}
 ],
 'hash_coverage':{'linked_objects':len(entries),'unchanged_vs_control':unchanged,'changed_vs_control':len(changed),'changes':[{k:x[k] for k in ('name','control_sha256','selected_sha256','actual_sha256')} for x in changed],'all_selected_files_exist_and_match':all(x['actual_matches_selected'] for x in entries),'unmatched_or_missing':[x['name'] for x in entries if not x['actual_matches_selected']]},
 'full_elf':{'audit':'out/128d-crash-ab-prepared/A/isa-evidence/full-elf.json','sha256':sha(e/'full-elf.json'),'elf_sha256':artifact_hashes['elf_final']['final_sha256'],'decoded_words':full['decoded_words'],'prohibited':len(full['prohibited']),'conditional_sme_sve_observations':len(full['observed_sme_sve']),'observations_match_audited_B_instruction_text':sme_matches},
 'hashes_initial':{k:v['initial_sha256'] for k,v in artifact_hashes.items()},
 'hashes_final':{k:v['final_sha256'] for k,v in artifact_hashes.items()},
 'artifact_hash_checks':artifact_hashes,
 'result':{'isa_audit':verdict,'global_provenance':v['checks']['global_provenance'],'candidate_unchanged':candidate_stable,'candidate_recompiled':False,'ftp_used':False,'physical_validation':False},
 'limits':['The two identity-changed objects and complete final ELF were audited; 730 other linked objects are retained by exact selected-object hash, not source-to-object provenance.','The 20 SME/SVE instructions match the separately audited B instruction text; guard proof is inherited from audited 128b control, whose linked driver archives are hash-identical.','Global source-to-object provenance remains NOT_ACCREDITED; this is an ISA-only result, not a physical validation or gameplay claim.'],
 'evidence':{'input_hashes':'out/128d-crash-ab-prepared/A/isa-evidence/input-hashes.json','input_hashes_sha256':sha(e/'input-hashes.json'),'changed_object_audits':['out/128d-crash-ab-prepared/A/isa-evidence/lift_session.o.json','out/128d-crash-ab-prepared/A/isa-evidence/buffer_cache.o.json'],'full_elf_audit':'out/128d-crash-ab-prepared/A/isa-evidence/full-elf.json'},
 'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()
}
(e/'isa-final.json').write_text(json.dumps(report,indent=2)+'\n')
(a/'isa-final.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':verdict,'linked':len(entries),'unchanged':unchanged,'changed':len(changed),'all_input_hashes_match':all_inputs_ok,'candidate_stable':candidate_stable,'full_decoded':full['decoded_words'],'full_prohibited':len(full['prohibited']),'conditional':len(full['observed_sme_sve']),'same_observations_as_B':sme_matches,'artifact_hashes_match':candidate_stable},indent=2))
