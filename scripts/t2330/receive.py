from pathlib import Path
import json,hashlib,sys,shlex,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';P=R/'out/t2328-af-variant';O=R/'out/t2330-af';O.mkdir(exist_ok=True)
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
m=read(P/'delivery-manifest.json');assert m['status']=='PASS_AF_VARIANT_THOR2_CPU_BANK' and m['generator']['commit']=='59d35b1ab73177231cc789ef0fd2f7902054fdcc'
expected=set(read(W/'metadata/tasks/T2214/recipe.json')['expected_members'])
for target in ['switch','thor']:
 t=m['targets'][target];assert len(t['objects'])==466 and {x['member'] for x in t['objects']}==expected
 assert sum(x['preserved'] for x in t['objects'])==5 and t['recompiled_objects']==461 and len(t['support'])==1
 for x in t['objects']+t['support']:
  assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256'];e=read(x['receipt']);r=read(e['compiler_receipt']);copy=dict(r);d=copy.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(copy,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==d==e['compiler_receipt_digest_sha256']
  assert sha(e['compiler_receipt'])==e['compiler_receipt_sha256'] and r['compile_returncode']==0 and r['object']['sha256']==x['sha256']
  assert e['generation_id']==m['generation_id'] and e['generator_commit']==m['generator']['commit']
  assert r['sources'][0]['sha256_before']==r['sources'][0]['sha256_after']==sha(r['sources'][0]['local_path'])==e['source_sha256']
  if x in t['objects']:assert sha(e['new_equivalent_source'])==e['source_sha256']
 require([x['path'] for x in t['objects']+t['support']])
for e in m['evidence'].values():assert sha(e['path'])==e['sha256']
assert sha(P/'result.json')==m['Thor2']['result_sha256'];proof=read(P/'result.json');assert proof['status']=='PASS_AF_THOR2_MEASURED'
for n,h in proof.get('evidence_sha256',{}).items():assert sha(P/n)==h
assert sha(R/'out/t2309-f3/F3-paridad-ME1.nro')=='cec8b768e253bff5da1c700c7c459846407f3fab3e630f5ad12def0022234296'
(O/'corpus.rsp').write_text('\n'.join(shlex.quote(x['path']) for x in m['targets']['switch']['objects'])+'\n')
for n in ['delivery-manifest.json','result.json','comparison.json','qemu64.json','af-bank.json']:shutil.copy2(P/n,O/n)
(O/'reception.json').write_text(json.dumps(dict(task='T2330',status='PASS_COMPLETE_RECEPTION',manifest_sha256=sha(P/'delivery-manifest.json'),targets={k:dict(objects=466,dispatch=1,recompiled=461,preserved=5) for k in ['switch','thor']},tests_repeated=False),indent=2)+'\n');print('PASS_COMPLETE_AF_RECEPTION')
