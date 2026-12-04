"""Finalize exact-image ISA verdict after the full streaming disassembly completes."""
from pathlib import Path
import json,sys,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3069');D=O.parent/'t3064';sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'full-final.json').read_text());c=json.loads((O/'local-checks.json').read_text());assert not a['prohibited'];assert a['decoded_words']>0
# Same historical libgcc routines are exempt only with freshly proved read-only-zero guards.
allowed={'__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save','__arm_za_disable','__arm_tpidr2_save'}
assert all(x[0] in allowed for x in a['observed_sme_sve']),a['observed_sme_sve'];assert json.loads((O/'guards.json').read_text())['readonly_zero']
b,sections,syms,ph=read(D/'switch-nx2.elf');segments=[]
for p in ph:
 if p[0]!=1 or not p[1]&1:continue
 selected=[(n,s) for n,s in sections.items() if s[2]&4 and s[5] and p[3]<=s[3] and s[3]+s[5]<=p[3]+p[5]];size=sum(s[5]for n,s in selected);assert size==p[5],(size,p[5]);segments.append(dict(address=p[3],bytes=p[5],section_bytes=size,sections=[n for n,s in selected]))
raw=json.loads((O/'raw-word-scan.json').read_text())
ranges=[(syms[name][3],syms[name][3]+syms[name][4]) for name in ['__arm_za_disable','__arm_tpidr2_save']]
assert all(any(lo<=int(hit['address'],16)<hi for lo,hi in ranges) for hit in raw['hits']), 'raw hit outside guarded routines'
assert len(raw['hits'])==len(a['observed_sme_sve'])==20
for n,r in c['artifacts'].items():assert sha(D/n)==r['sha256']
r=dict(task='T3069',status='PASS_FINAL_ISA_WITH_GUARDED_LIBGCC_EXCEPTIONS',NRO_sha256=c['artifacts']['T3064-present-waits.nro']['sha256'],artifacts=c['artifacts'],coverage=dict(final_executable_segments=segments,all_executable_segments_covered=True,decoded_words=a['decoded_words'],raw_words=c['raw_words'],selected_inputs=c['loads'],identical_T2643_control=c['inherited_identical'],changed_inputs=c['changed'],input_and_relocated_changed_object='PASS',other_inputs='All retained executable bytes examined in full final-image scan; no inherited full ISA PASS assumed.'),exceptions=dict(guarded_SME_observations=a['observed_sme_sve'],proof='out/t3069/guards.json',unguarded=0),prohibited=0,evidence={str(p.relative_to(O)):sha(p)for p in O.glob('*.json') if p.name!='receipt.json'},limits=['Static ISA gate only; not Horizon execution or scene readiness.','Source-object provenance remains PARTIAL_DIAGNOSTIC, independent of final ISA coverage.','Raw sweep uses established forbidden-register/flag/SME masks; objdump follows ELF mapping symbols.'])
r['incremental']=json.loads((O/'incremental/receipt.json').read_text());r['normalization']=json.loads((O/'normalization.json').read_text());r['coverage']['inherited_baseline_scope']='T3061 full audited final image plus T2643 exact control hashes; complete T3064 final image scanned afresh';r['baseline_T3027_sha256']=sha(O.parent/'t3027/receipt.json')
r['incremental_driver']=dict(origin_commit='8c1288965738f5bf894a097ff085239f221852ee',path='scripts/t3052/isa.py',sha256='f0e5cc99acfe6db7b3c5f903d50e5db971f527dd42fb28f0c3219a8a471a3cc2');assert sha(W/'scripts/t3052/isa.py')==r['incremental_driver']['sha256']
r['control_coverage']=json.loads((O/'control-coverage.json').read_text());assert r['incremental']['nro_sha256']==r['NRO_sha256'];assert any(x['path'].endswith('(backend.cpp.o)') and x['spans'] for x in r['incremental']['changed']);assert any(x['path'].endswith('/lift_overlay.o') and x['spans'] for x in r['incremental']['changed'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r['coverage']['decoded_words'],len(a['observed_sme_sve']))
