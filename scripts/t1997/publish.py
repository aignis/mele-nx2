"""Publish read-only F1a ISA receipt, after compare.py, scan.py and binding.py."""
from pathlib import Path
import sys,json,hashlib,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1992-f1a';E=O/'isa-evidence-t1995'
def load(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
v=load(O/'verification.json');hashes={k:sha(O/k) for k in v['artifacts']};assert all(hashes[k]==x['sha256'] for k,x in v['artifacts'].items());assert v['link']==v['check_nro']=='PASS'
base=load(R/'out/t1980-f0/isa-t1985.json');assert base['status']=='PASS_ISA_ONLY'
for k,h in base['artifacts'].items():assert sha(R/'out/t1980-f0'/k)==h
scan=load(E/'isa.json');raw=load(E/'raw-word-scan.json');guards=load(E/'guards.json')
assert not scan['prohibited'] and len(scan['observed_sme_sve'])==20
assert {int(x['address'],16) for x in raw['hits']}=={int(x[1].split(':')[0],16) for x in scan['observed_sme_sve']}
assert guards['readonly_zero'] and len(guards['proofs'])==2
for name in ['segment-coverage','nro-elf-binding','libgcc-final']:assert load(E/(name+'.json'))['status']=='PASS'
z=load(E/'global-zero-calls.json');assert z['pf_bridge_calls']==0 and z['pass_zero_calls'] and z['sha256']==hashes['F1a-quota-no-profiler-ME1-nx2.elf']
delta=load(E/'input-delta.json');changed=load(E/'changed-input-binding.json');integration=load(E/'integration-gate.json')
assert delta['changed_direct_inputs']==len(changed)==468
assert integration['corpus_objects']==466 and integration['global_zero_calls']==0
assert load(E/'guest-symbol-coverage.json')['status']=='PASS'
# Preserve canonical scripts in sibling directories so imports remain reproducible.
source=Path(__file__).resolve().parents[1]
for name in ['t1995','t1997']:
 dest=E/'tools'/name;dest.mkdir(parents=True,exist_ok=True)
 for p in (source/name).glob('*.py'):
  if p.resolve()!=(dest/p.name).resolve():shutil.copy2(p,dest/p.name)
proof={str(p.relative_to(E)):sha(p) for p in sorted(E.rglob('*')) if p.is_file() and p.suffix in ('.json','.py','.log','.dis')}
r=dict(task='T1997',preparation_task='T1995',status='PASS_ISA_ONLY',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts=hashes,
 verification_sha256=sha(O/'verification.json'),parent_ISA_sha256=sha(R/'out/t1980-f0/isa-t1985.json'),candidate_link_index_sha256=sha(O/'link-index.json'),integration=integration,
 scope='Incremental input identities against F0:468 changed direct objects fully accounted by final map retained/discarded executable sections; unchanged inputs inherited by hash including187 renderer members. Full final ELF instruction disassembly and raw executable-word sweep covers resolved code, veneers and inherited code without repeating standalone input-object scans.',
 input_delta=dict(ordered_LOAD_count=554,unique_changed_direct_objects=468,unchanged_unique_direct_inputs=sum(x.get('equal_F0') is True for x in delta['inputs']),renderer_members_preserved=187),
 coverage=load(E/'coverage.json'),segments=load(E/'segment-coverage.json'),NRO_binding=load(E/'nro-elf-binding.json'),guards=guards,full_ELF=scan,raw_scan=raw,libgcc=load(E/'libgcc-final.json'),global_zero_calls=z,
 proof_sha256=proof,evidence_directory='out/t1992-f1a/isa-evidence-t1995',
 reproduction=['python3 tools/t1995/compare.py --map ../F1a-quota-no-profiler-ME1.map --out .','python3 tools/t1995/scan.py --verification ../verification.json --elf ../F1a-quota-no-profiler-ME1-nx2.elf --nro ../F1a-quota-no-profiler-ME1.nro','python3 tools/t1997/binding.py','python3 tools/t1997/guest-coverage.py','python3 tools/t1997/publish.py'],
 limits=['ISA-only, no global provenance/functional/physical/performance PASS; inherited source-to-object provenance remains incomplete.',
 'Uses accredited baseline auditor and selected raw policy masks, not exhaustive proof of all architecture extensions or runtime control flow.',
 'Changed executable sections bound by selected object hash and map provider, address, size; resolved instructions audited in final ELF, not independent replay of every relocation.',
 'Generated NRO metadata +0x10..+0x80 skipped by verified branch; all remaining mapped bytes and segment padding checked. Assets and runtime relocation behavior not executed.',
 'Zero-hook criterion confirmed for this complete unstripped ELF; game behavior and physical checkpoint acceptance remain external gates.',
 'Reproduction requires preserved input objects/archives and external pinned tools.'],candidate_modified=False,candidate_recompiled=False,FTP=False)
(O/'isa-t1997.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS_ISA_ONLY',hashes['F1a-quota-no-profiler-ME1.nro'])
