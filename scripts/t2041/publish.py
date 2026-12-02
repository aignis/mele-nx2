"""Publish the read-only incremental F1 ISA verdict after compare, scan and binding."""
from pathlib import Path
import hashlib,json,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2033-f1';E=O/'isa-evidence-t2041';P=R/'out/t1992-f1a'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=load(O/'verification.json');receipt=load(O/'receipt.json');assert v['link']==v['check_nro']=='PASS'
hashes={k:sha(O/k) for k in receipt['artifacts']}
for k,h in hashes.items():assert h==receipt['artifacts'][k]['sha256']==v['artifacts'][k]['sha256']
parent=load(P/'isa-t1997.json');assert parent['status']=='PASS_ISA_ONLY'
for k,h in parent['artifacts'].items():assert sha(P/k)==h
scan=load(E/'isa.json');raw=load(E/'raw-word-scan.json');guards=load(E/'guards.json')
assert not scan['prohibited'] and len(scan['observed_sme_sve'])==20
assert {int(x['address'],16) for x in raw['hits']}=={int(x[1].split(':')[0],16) for x in scan['observed_sme_sve']}
assert guards['readonly_zero'] and len(guards['proofs'])==2
for name in ['segment-coverage','nro-elf-binding','libgcc-final','guest-symbol-coverage','global-zero-calls-reused']:assert load(E/(name+'.json'))['status']=='PASS'
z=load(O/'global-call-gate.json');assert z['pf_bridge_calls']==0 and z['pass_zero_calls'] and z['sha256']==hashes['F1-runtime-ME1-nx2.elf']
delta=load(E/'input-delta.json');changed=load(E/'changed-input-binding.json');guest=load(E/'guest-symbol-coverage.json')
assert delta['changed_direct_inputs']==len(changed)>0 and delta['renderer_members_preserved']==187
assert all(x['all_executable_input_sections_accounted'] for x in changed)
assert guest['guest_symbols']==75320 and guest['exact_guest_symbol_name_and_size_set'] and guest['all_entries_aligned_executable']
proof={str(p.relative_to(E)):sha(p) for p in sorted(E.rglob('*')) if p.is_file() and p.suffix in ('.json','.py','.log','.dis')}
r=dict(task='T2041',status='PASS_ISA_ONLY',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts=hashes,verification_sha256=sha(O/'verification.json'),candidate_receipt_sha256=sha(O/'receipt.json'),candidate_link_index_sha256=sha(O/'link-index.json'),parent_ISA_sha256=sha(P/'isa-t1997.json'),scope='Incremental identities against accepted F1a/T1997, all changed object executable sections bound by map to final ELF or discarded; full final resolved ELF disassembly and raw executable-word sweep; every executable segment and NRO mapped byte accounted.',input_delta=dict(ordered_LOAD_count=delta['ordered_LOAD_count'],changed_unique_direct_objects=len(changed),unchanged_unique_direct_inputs=sum(x['equal_F1a'] for x in delta['inputs']),renderer_members_preserved=187,changed_objects=[dict(path=x['path'],sha256=x['sha256']) for x in changed]),guest_coverage={k:v for k,v in guest.items() if k!='entries'},coverage=load(E/'coverage.json'),segments=load(E/'segment-coverage.json'),NRO_binding=load(E/'nro-elf-binding.json'),guards=guards,full_ELF=scan,raw_scan=raw,libgcc=load(E/'libgcc-final.json'),global_zero_calls=dict(reexecuted=False,source='out/t2033-f1/global-call-gate.json',sha256=sha(O/'global-call-gate.json'),gate=z),proof_sha256=proof,evidence_directory='out/t2033-f1/isa-evidence-t2041',reproduction=['python3 tools/compare.py','python3 tools/scan.py --verification ../verification.json --elf ../F1-runtime-ME1-nx2.elf --nro ../F1-runtime-ME1.nro','python3 tools/binding.py','python3 tools/publish.py'],limits=['ISA-only; no global provenance, functional, physical or performance PASS.','Unchanged input ISA inherited by exact whole-file hashes; renderer additionally compared across all187 members.','Source-to-object provenance of inherited inputs remains incomplete.','Uses pinned baseline auditor and selected raw policy masks; not exhaustive proof of all architecture extensions or runtime control flow.','Changed code bound by map provider/address/size; resolved instructions scanned in final ELF, not independent replay of every relocation.','Generated NRO metadata +0x10..+0x80 skipped by verified branch; all other mapped bytes and padding verified. Assets and runtime relocation behavior not executed.','Reproduction requires preserved input objects/archives and pinned external tools.'],candidate_modified=False,candidate_recompiled=False,FTP=False)
(O/'isa-t2041.json').write_text(json.dumps(r,indent=2));print('PASS_ISA_ONLY',hashes['F1-runtime-ME1.nro'],len(changed),'changed inputs')
