from pathlib import Path
import hashlib,json,struct,subprocess,sys,datetime
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parent;W=Path('/home/icasula/e1-t1517-safe-dispatch');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
first=json.loads((O/'tests/first-qemu.json').read_text());assert first['status']=='PASS'
results=json.loads((O/'tests/results.json').read_text());assert len(results)==7 and all(r['status']=='PASS' for r in results)
for name in ['pilot','pilot-profile','pilot-production']:
 r=json.loads((O/'tests'/name/'comparison.json').read_text());assert r['status']=='PASS' and r['cases']==64 and not r['failures']
meta=json.loads((O/'tests/metadata-proof.json').read_text());assert all(r['read_only'] and r['local_labels_not_global'] for r in meta['ELF']) and meta['negative_veneer_cases']==8
rows=json.loads((O/'tests/off-proof.json').read_text());assert len(rows)==3 and all(r['payload_relocations_symbols_identical'] for r in rows)
empty=[]
for p in (O/'objects-test-only').glob('*-off.o'):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n=struct.unpack_from('<HH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];assert not any(s[2]&2 and s[5] for s in ss);assert not any(s[2]&0x400 and s[5] for s in ss);empty.append(dict(path=str(p.relative_to(O)),sha256=sha(p),allocated_payload_bytes=0,TLS_bytes=0))
assert len(empty)==4
(O/'tests/default-off-empty.json').write_text(json.dumps(empty,indent=2))
# Preserve both the live bridge reference and authoritative 126/127 package identities.
ref=O.parent/'126-jumptable-savedata-prepared';identity=json.loads((ref/'identity-effective.json').read_text());refs=[]
for p in [ref/'identity-effective.json',ref/'receipt.json',O.parent/'127-cpu-jumptables/receipt.json',O.parent/'127-cpu-jumptables/objects/code_008.o',O.parent/'126-cpu-jumptable/objects/code_111.o']:
 refs.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
source='runtime/bare/dispatch_guest.S';original=subprocess.check_output(['git','-C',str(W),'show','c85e5579:'+source]);assert (W/source).read_bytes()==original
refs.append(dict(path='/home/icasula/e2-t1497-compose126/'+source,sha256=sha(Path('/home/icasula/e2-t1497-compose126')/source),bytes=len(original)))
assert refs[-1]['sha256']==hashlib.sha256(original).hexdigest()
for key in ['NRO','ELF']:
 p=ref/identity[key]['name'];assert sha(p)==identity[key]['sha256'];refs.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
(O/'reference.json').write_text(json.dumps(dict(reference_126=identity['composition_commit'],planned_127='exact 126 + ../127-cpu-jumptables',files=refs,dispatch_source_unmodified=True),indent=2))
fault=(O/'tests/fault-context.txt').read_text();assert 'guest_sp=ffffffffffffffff' in fault and fault.count('SAFE_GPR ')==16 and fault.count('SAFE_VEC ')==32
isa=[]
for p in sorted((O/'objects-test-only').glob('*.o')):
 dest=p.with_suffix('.isa.json');r=subprocess.run(['python3',str(O/'tests/audit.py'),str(p),str(dest)],capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;q=json.loads(dest.read_text());assert not q['prohibited'] and not q['observed_sme_sve'];isa.append(q)
(O/'tests/isa-summary.json').write_text(json.dumps(isa,indent=2))
report=dict(default='OFF',bridge_cases=224,native_qemu_lifter_cases=192,concurrent_lookups_per_platform=640000,metadata_read_only=True,context_record_persisted=True,producer_timeout_partial=True,close_timeout_partial=True,close_failure_partial=True,orphan_never_clean=True,OFF_reference_pieces=3,OFF_empty_objects=4,ISA_words=sum(r['decoded_words'] for r in isa),ISA_prohibited=0,ISA_SME_SVE=0,game_activation_permitted=False,full_NRO_produced=False,limits=['No production game producer inventory/bindings/quiescence certification supplied; no actual frontend shutdown integration enabled.','Safe-lifter arithmetic PF/AF generation is pre-existing unmodeled behavior. Bridge preserves supplied soft flags; native-lifter comparisons cover CF/ZF/SF/OF. Exploratory full-flag mismatch retained, not counted as PASS.','Typed internal CALL is limited to certified same-owner veneers; arbitrary/cross-owner interior CALL is refused.','Legacy translations reject ON; full safe corpus generation, guest/HLE boundaries and producer admission must be independently certified before game activation.','No Horizon/game validation or full linked-candidate ISA/review performed.'])
(O/'tests/final-result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
