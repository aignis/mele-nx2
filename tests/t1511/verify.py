from pathlib import Path
import hashlib,json,csv,struct,re,sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parent;S=O/'t1511';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
retained=json.loads((S/'retained-scan.json').read_text());assert sha(O/'functions.jsonl')==retained['sha256']
rows=[json.loads(l) for l in (O/'functions.jsonl').open()];by={(r['Entry'],int(pc)):ts for r in rows for pc,ts in (r['Tables'] or {}).items()}
candidates=list(csv.DictReader((O.parent/'126-jumptable-audit/candidates.tsv').open(),delimiter='\t'));assert len(candidates)==435
coverage=[]
metadata={(r['Function'],r['Jump']):r for r in json.loads((S/'contexts-metadata-before.json').read_text())}
for r in candidates:
 key=(int(r['function'][6:],16),int(r['jump'],16));assert key in by
 m=metadata[(r['function'],key[1])];coverage.append(dict(function=r['function'],jump=r['jump'],included_in_baseline_827=True,unique_targets=len(by[key]),finite_context_count=m['Metadata']['Count'] if m['OK'] else None))
(S/'candidates.json').write_text(json.dumps(coverage,indent=2))
g=(O.parent/'126-cpu-jumptable/guest_image.bin').read_bytes();assert hashlib.sha256(g).hexdigest()=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
example=metadata[('_fn_0x142a0',0x14311)]['Metadata'];assert example['TableAddr']==0x1cf8454 and example['Count']==18
ts=[example['TableAddr']+struct.unpack_from('<i',g,example['TableAddr']+4*i)[0] for i in range(18)];assert set(ts)==set(by[(0x142a0,0x14311)]) and len(set(ts))==6
(S/'t1501-example.json').write_text(json.dumps(dict(function='0x142a0',jump='0x14311',table='0x1cf8454',entries=18,unique_targets=6,targets=list(map(hex,ts)),included_in_baseline=True),indent=2))
cap=json.loads((S/'cap.json').read_text());assert cap['instructions']==cap['decoded_by_production_sized_path']==212063 and cap['indirect_jumps']==[] and cap['boundary_errors']==[] and cap['not_in_sized_cfg']==[] and cap['sized_cap']==0 and cap['linear_end']==0xc8b013
source=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_213.s');txt=source.read_text();i=txt.index('.globl _fn_0xb3f130\n');j=txt.find('.globl ',i+20);block=txt[i:j if j>=0 else len(txt)];pcs={int(a,16) for a in re.findall(r'// 0x([0-9a-f]+): ',block)};assert pcs==set(json.loads((S/'cap-pcs.json').read_text()))
for r in json.loads((S/'baseline/intact-objects.json').read_text()):assert sha(Path(r['path']))==r['sha256']
q=json.loads((S/'qemu/comparison.json').read_text());assert q['status']=='PASS' and q['cases']==64 and not q['failures']
isa=json.loads((S/'isa.json').read_text());assert not isa['prohibited'] and not isa['observed_sme_sve']
proof=json.loads((S/'function-code-proof.json').read_text());assert proof['changed']==['_fn_0x7b330'] and proof['unchanged']==16
new=json.loads((S/'new-tables.json').read_text());cfg=json.loads((S/'generated/cfg.json').read_text());old=next(r for r in rows if r['Entry']==0x7b330);assert len(cfg['JumpTables'])==len(old['Tables'])+2
for pc,ts0 in old['Tables'].items():assert cfg['JumpTables'][pc]==ts0
for r in new:
 assert r['domain']==list(range(6));table=int(r['table'],16);assert [hex(table+struct.unpack_from('<i',g,table+4*i)[0]) for i in range(6)]==r['targets'];assert cfg['JumpTables'][str(int(r['jump'],16))]==list(map(lambda t:int(t,16),r['targets']))
 assert all(0x7b330<=int(t,16)<0x8132a for t in r['targets'])
new_matches=[r for r in json.loads((S/'contexts-metadata.json').read_text()) if r['OK'] and not metadata[(r['Function'],r['Jump'])]['OK']];assert {(r['Function'],r['Jump']) for r in new_matches}=={('_fn_0x7b330',0x7e595),('_fn_0x7b330',0x7f098)}
remaining=[];counts={}
for r in json.loads((O.parent/'126-jumptable-audit/contexts.json').read_text()):
 if (int(r['function'][6:],16),r['jump']) in by or r['jump'] in (0x7e595,0x7f098):continue
 if '[' in r['op']:reason='runtime memory target: unindexed indirect slot, no constant table/index domain'
 elif r['jump'] in (0x10652c,0x1c97478):reason='forwarded RSI callback: no constant target or finite table domain established'
 else:reason='register target loaded from memory: no constant table/index domain established'
 counts[reason]=counts.get(reason,0)+1;remaining.append(dict(function=r['function'],jump=hex(r['jump']),reason=reason,context=r['context']))
assert len(remaining)==9060
(S/'remaining-sites.json').write_text(json.dumps(remaining,separators=(',',':')))
result=dict(task='T1511 (scan exclusions)',baseline_scan_preserved=True,capped_function_closed=True,capped_function_instructions=212063,cap_indirect_jumps=0,candidate_sites_covered=435,t1501_scope='All 435 supplied candidates included in retained 827 sites; covers reported 240-site subset. Exact 240-row selection not separately provided. Example 18 entries / 6 unique targets independently verified.',recovered_sites=829,recovered_target_relations=5719,additional_sites=2,additional_targets=12,changed_functions=['0x7b330'],changed_objects=['code_008.o'],intact_corpus_objects=465,intact_functions_in_changed_object=16,remaining_sites=len(remaining),remaining_reasons=counts,total_dispatch_coverage_claimed=False)
(S/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
