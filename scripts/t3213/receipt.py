from pathlib import Path
import hashlib,json,subprocess
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3213';G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
head=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3213-joint-cuts'],text=True).strip();new=json.loads((O/'objects.json').read_text())['objects'];assert len(new)==2
old=json.loads((R/'out/t3179/objects.json').read_text())['objects'];replaced={x['member']for x in new};inherited=[x for x in old if x['member']not in replaced];assert len(inherited)==17
rows=inherited+new
base=json.loads((R/'out/t3179/receipt.json').read_text());base_head=base['source_head'];changed=set(subprocess.check_output(G+['diff','--name-only',base_head,head],text=True).splitlines())
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256'];rec=json.loads(Path(row['receipt']).read_text());assert rec['compile_returncode']==0
 for d in rec['sources']+rec['headers']:
  if row in inherited:
   assert d['git_path']not in changed,(row['member'],d['git_path']);continue
  blob=subprocess.check_output(G+['show',head+':'+d['git_path']]);assert hashlib.sha256(blob).hexdigest()==d['sha256_after'],(row['member'],d['git_path'])
checks=[];audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
for row in new:
 out=O/(row['member']+'.isa.json');p=subprocess.run(['python3',str(audit),row['path'],str(out)],capture_output=True,text=True);assert p.returncode==0,p.stderr;result=json.loads(out.read_text());assert result['decoded_words']>0 and not result['prohibited'] and not result['observed_sme_sve'];checks.append(dict(member=row['member'],report=str(out),sha256=sha(out)));print('PASS new object ISA',row['member'],flush=True)
tests=json.loads((O/'test.json').read_text());main=json.loads((O/'joint-test.json').read_text());regression=json.loads((O/'regression-test.json').read_text());assert main['status']==regression['status']=='PASS';assert len(tests['results'])==9
traces=[]
for row in tests['results']:
 directory=Path(row['run']);trace=directory/'sdmc:/switch/joint-main.jsonl';files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in sorted(directory.rglob('*'))if p.is_file()]
 item=dict(mode=row['mode'],run=str(directory),files=files)
 if row['mode']!='writefail':
  raw=[json.loads(l)for l in trace.read_text().splitlines()];item['cuts']=[r['cut']for r in raw if r.get('kind')=='cut'];item['closed']=raw[-1];item['admitted']=[p['admitted']for p in raw if p.get('kind')=='present'];item['waited']=[p['waited']for p in raw if p.get('kind')=='present']
 traces.append(item)
original=json.loads((W/'scripts/t3213/regression/manifest.json').read_text())
for row in original['rows']:assert hashlib.sha256(subprocess.check_output(G+['show',head+':'+row['fixture']])).hexdigest()==row['sha256']
result=dict(task='T3213',status='PASS_LOCAL_CUT_CONTRACT_BANK_AND_OBJECTS',source_commit=head,objects=rows,modified_objects=new,inherited_objects=inherited,new_input_isa=checks,inheritance_proof=dict(reference_head=base_head,reference_receipt=str(R/'out/t3179/receipt.json'),reference_receipt_sha256=sha(R/'out/t3179/receipt.json'),method='Exact object and generated receipt hashes; none of the 17 inherited compiler dependency Git paths changed since the fully checked reference tree'),tests=dict(path=str(O/'joint-test.json'),sha256=sha(O/'joint-test.json'),reports=main['reports']),original_regression=original,regression_reader=dict(path=str(O/'regression-test.json'),sha256=sha(O/'regression-test.json'),results=regression['cases']),trace_manifest=traces,contract=dict(minimum_cuts=4,indices='C0..C3 consecutive real RV_FRAME; retain further real cuts until post-DONE3 edge',done3_cut_count='Number of cuts already observed when the third distinct selected ticket completes; UINT64_MAX if absent',post_done_cut='cut_count > done3_cut_count, and at least C0..C3; no synthetic cut',duplicate_admissions='Record and invalidate; never deduplicate a forged or repeated admission silently',cpu='Only consecutive endpoints with valid handle/frequency/result/monotonicity produce numeric CPU'),integration=['T3179 original COMPLETE qualification withdrawn; its 19 input object ISA/provenance checks remain independent and valid','Use corrected producer gate and reader; do not infer three main CPU intervals from three tickets','These local joint-main object/source changes are based on b1cf8764; E2 must port the cut guard/closed metadata into current T3211/T3208 writer (08c97bd6), retaining its newer IO/frame/close hooks; do not overwrite that writer wholesale','Recompile every dependent object after the port, then final clean link/check_nro/ISA and full NRO-reader bank before console','T3147 closed-menu candidate images await exact final NRO'],limits=['AArch64 Linux QEMU with actual CP capture/allocator/overlay/joint/present/scene writers; GPU/main absolute CPU readings and scene anchors simulated','The strict assay reader is delivered here; final combined E2 reader must consume the new proof fields and reject the archived original rows','No NRO, Horizon, physical measurement or performance claim'],nro=False,physical=False)
(O/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');dest=W/'metadata/tasks/T3213/receipt.json';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(result,indent=2)+'\n');print('PASS 19-object bound manifest, 2 changed, 17 inherited; 9 bank cases')
