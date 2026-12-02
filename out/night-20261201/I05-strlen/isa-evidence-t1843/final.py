"""Publish ISA-only verdict after all independent final-artifact checks."""
from pathlib import Path
import hashlib,json,datetime,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I05-strlen';I=O.parent/'I02-quota-native';E=O/'isa-evidence-t1843';Q=O.parent/'fast-strlen'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
v=read(O/'verification.json');vh=sha(O/'verification.json');assert v['checks']['clean_link']==v['checks']['check_nro']=='PASS'
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
for x in v['artifacts'].values():assert sha(R/x['path'])==x['sha256']
frozen=read(O/'frozen-inputs.json');base=read(I/'frozen-inputs.json');assert len(frozen)==len(base)==546
assert [Path(a['path']).name for a,b in zip(frozen,base) if a['sha256']!=b['sha256']]==['lift_dispatch.o']
cwd=Path(read(O/'link-command.json')['cwd'])
for x in frozen:assert sha(x['path'])==x['sha256']
for x in frozen[466:532]:assert sha(cwd/Path(x['path']).name)==x['sha256']
assert sha(cwd/'lift_dispatch.o')==read(Q/'compose-recipe.json')['objects'][0]['sha256']
m=(R/v['artifacts']['map']['path']).read_text();allocated=m.split('Linker script and memory map',1)[1]
assert 'fast-strlen/OFF' not in m
for n in ['lift_dispatch.o','bare_dispatch_guest.o','dispatch_gen.o']:assert re.search(r'0x[0-9a-f]+\s+0x[0-9a-f]+\s+'+re.escape(n),allocated)
for n in ['nro-elf-binding.json','segment-coverage.json','input-preservation.json','linked-dispatcher.json','linked-table-index.json','libgcc-final.json','linked-quota-dispatch.json','linked-active-dispatch.json']:assert read(E/n)['status']=='PASS'
scan=read(E/'isa.json');cov=read(E/'coverage.json');guards=read(E/'guards.json');assert not scan['prohibited'] and len(scan['observed_sme_sve'])==20 and guards['readonly_zero']
assert cov['raw_all_executable_words']==sum(x['bytes']//4 for x in read(E/'segment-coverage.json')['executable_segments'])
assert sha(O/'verification.json')==vh
for x in v['artifacts'].values():assert sha(R/x['path'])==x['sha256']
result=dict(task='T1843',status='PASS_ISA_ONLY',verdict='PASS',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hashes=dict(artifacts={k:x['sha256'] for k,x in v['artifacts'].items()},verification=vh,parent_isa=sha(I/'isa.json'),recipe=sha(Q/'compose-recipe.json'),preflight=sha(O/'preflight.json')),scope='HASH_INHERITED_I02_COVERAGE_PLUS_CHANGED_OBJECT_FINAL_RELOCATION_BINDING_AND_ADDITIONAL_FULL_SCAN',full_elf_audit=scan,executable_coverage=cov,guards=guards,raw_word_scan=read(E/'raw-word-scan.json'),executable_segment_coverage=read(E/'segment-coverage.json'),binding=read(E/'nro-elf-binding.json'),preservation=dict(total_inputs=546,unchanged_inputs=545,changed=['lift_dispatch.o'],LOAD_count=554,staged_runtime_hashes_checked=66,all_corpus_barriers_preserved_by_hash=True),linked_active_dispatch=read(E/'linked-active-dispatch.json'),linked_quota_dispatch=read(E/'linked-quota-dispatch.json'),linked_lookup=read(E/'linked-dispatcher.json'),linked_rows_index=read(E/'linked-table-index.json'),integration_reference=v['integration_reference'],evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},candidate_modified=False,physical_validation=False,limits=['ISA compatibility only; no physical startup/performance, functional or weak-order proof','PARTIAL_DIAGNOSTIC inherited source-object provenance; no global PASS','20 SME/SVE observations exclusively in readonly-zero guarded libgcc helpers; no unwinder cntd exception','First 128 NRO bytes are generated header; remaining mapped bytes and zero alignment padding match ELF','403 retained executable ON relocations verified; discarded me1_diag_block excluded; merged strings checked by bytes; GOT contents/relaxations and explicit wrap destinations verified','Data/eh_frame relocations inventoried, not byte-replayed; final mapped data bound ELF/NRO; semantic/TLS/startup review separate','Inherited I02 evidence validated by hashes; additional final full scan does not repeat functional banks. Independent review remains separate; no compilation, link or FTP'])
(O/'isa.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS_ISA_ONLY',scan['decoded_words'],v['artifacts']['nro']['sha256'])
