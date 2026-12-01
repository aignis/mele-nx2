from pathlib import Path
import json,collections,csv,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/9060-site-classification');P=O.parent/'127-cpu-jumptables'
raw=json.loads((P/'t1511/remaining-sites.json').read_text());assert hashlib.sha256((P/'t1511/remaining-sites.json').read_bytes()).hexdigest()=='49097d3732ddffa8bcad1f8b2dd339d67bbcbc591881d059981cfe99db1b22fd'
sites=[json.loads(l) for l in (O/'sites.jsonl').open()];fn=[json.loads(l) for l in (O/'functions.jsonl').open()];summary=json.loads((O/'summary.json').read_text());assert len(sites)==9060 and len(fn)==8923
assert {(int(r['function'][6:],16),int(r['jump'],16)) for r in raw}=={(r['function'],r['jump']) for r in sites};assert len({r['jump'] for r in sites})==9060
assert dict(collections.Counter(r['category'] for r in sites))==summary['classification_counts'];assert summary['demonstrated_omitted_destination_relations']==summary['demonstrated_omitted_unique_targets']==0
assert not any(r['static_table_domain_proven'] or r['demonstrated_omitted_targets'] or r['missing_translation_demonstrated'] for r in sites)
assert {r['function'] for r in fn}=={r['function'] for r in sites};assert sum(r['excluded_sites'] for r in fn)==9060
src=json.loads((O/'source-binding.json').read_text());base={r['source']:r['sha256'] for r in json.loads((P/'source-hashes.json').read_text())};manifest={n:h for l in (P/'SHA256SUMS').read_text().splitlines() for h,n in [l.split(None,1)]}
for r in src:
 if r['path'].endswith('/t1511/code_008.s'):assert r['sha256']==manifest['t1511/code_008.s']
 elif r['path'].endswith('/guest_modules_synth.s'):assert not any(s['source']==r['path'] for s in sites)
 else:assert base[r['path']]==r['sha256'],r['path']
edges={(e['caller'],e['site'],e['callee'],e['operation']) for l in (O/'direct-callgraph.jsonl').open() if (e:=json.loads(l))}
rels=json.loads((O/'anchor-related-exclusions.json').read_text())
assert summary['anchor_forward_related_excluded_functions']==len({r['function'] for r in rels})==8
assert summary['anchor_forward_related_excluded_sites']==8
for r in rels:
 assert r['function'] in {s['function'] for s in sites} and 1<=r['distance']<=2
 for e in r['path']:assert (e['caller'],e['site'],e['callee'],e['operation']) in edges
anchors=json.loads((O/'anchor-functions.json').read_text());expected={0x1625d00:'scePadOpen',0x1627200:'scePadReadState',0x1648010:'scePadInit'}
for a in anchors:assert any(x['depth']==0 and x['name']==expected[a['anchor']] for x in a['pad_api_calls'])
obj=json.loads((O/'object-handle-tables.json').read_text());assert len(obj)==3
for r in obj:assert r['index_mask']==0x3ffff and r['finite_object_index_count']==262144 and not r['complete_table_in_image'] and not r['demonstrated_omitted_code_targets']
for name,count in [('sites.csv',9060),('functions.csv',8923)]:
 with (O/name).open() as f:
  reader=csv.DictReader(f);assert len(reader.fieldnames)==len(set(reader.fieldnames)) and 'confidence' in reader.fieldnames;assert sum(1 for _ in reader)==count
errors=json.loads((O/'decode-errors.json').read_text());assert len(errors)==228 and all(any(op in e[2] for op in ['BEXTR','ANDN','BLSI','BLSR']) for e in errors)
result=dict(status='PASS',site_partition=9060,functions=8923,exact_source_bindings=len(src),raw_site_identity_preserved=True,source_hashes_match_frozen_inputs=True,anchor_direct_imports_verified=True,anchor_paths_verified=True,finite_object_index_is_not_code_domain=True,unsupported_bmi_is_explicit=True,omitted_target_count_not_a_completeness_claim=True)
(O/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
