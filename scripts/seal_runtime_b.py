from pathlib import Path
import hashlib,json,shutil,subprocess,sys,datetime
r=Path(__file__).resolve().parents[1];c=sys.argv[1];target='77b-context-ME1' if c=='77b' else '80b-cpu-combined-ME1';o=r/f'out/t{c}';b=r/f'runtime/switch/build-{target}';source=Path(f'/home/icasula/e1-t{c}-runtime/out/t874/delivery.json');d=json.loads(source.read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((o/'before-final.json').read_text())==json.loads((o/'after-final.json').read_text())
assert not json.loads((o/'isa.json').read_text())['prohibited']
q=o/'qemu-full/summary.json';assert json.loads(q.read_text())['status']=='PASS'
historical=Path('/home/icasula/e2-t77b-nro/out/t77b/historical.json');assert json.loads(historical.read_text())['status']=='PASS'
for p,h in d['evidence'].items():assert sha(p)==h
for key in ['corpus_rsp','corpus_manifest','synth_manifest']:
 if key in d:assert sha(d[key])==d[key+'_sha256']
selected={x['name']:x for x in d['runtime_replacements']};configuration=[]
for p in sorted(b.glob('*.o')):
 row=dict(name=p.name,sha256=sha(p))
 if p.name in selected:
  x=selected[p.name];assert sha(p)==x['sha256']
  for key in ['compiler_audit','effective_macros','depfile']:assert sha(x[key])==x[key+'_sha256']
  row.update(origin='E1 corrected runtime',compiler_audit=json.loads(Path(x['compiler_audit']).read_text()),effective_macros=Path(x['effective_macros']).read_text(),receipt=x)
 else:row.update(origin='exact inherited70 object',reference='/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1/'+p.name,configuration_evidence='historical70 binary preserved; historical per-object preprocessor dump unavailable; no recompilation or new macro attribution')
 configuration.append(row)
sys.path.insert(0,str(r/'scripts'));from runtime_config import inspect
elf=b/f'{target}-nx2.elf';config=inspect(elf);assert config['status']=='PASS' and all(config['six_core_calls'].values()) and not config['errors']
assert 'RESULT: PASS' in (o/'validate.log').read_text()
assert 'CONFIG_HLE' not in (o/'run-link.log').read_text()
for rel,h in d['sources'].items():assert sha(r/rel)==h
for row in configuration:
 if row['origin']=='exact inherited70 object':assert row['sha256']==sha(row['reference'])
stage=Path('/home/icasula/nro-staging-20261127');nro=stage/f'{target}.nro';assert not nro.exists();shutil.copy2(r/f'runtime/switch/{target}.nro',nro)
symbols=stage/f'{target}-symbols';symbols.mkdir(exist_ok=False);syms={}
for p in [elf,b/f'{target}.map']:
 t=symbols/p.name;shutil.copy2(p,t);syms[str(t)]={'sha256':sha(t),'bytes':t.stat().st_size}
previous=json.loads(Path(d['previous_delivery']).read_text())
for p,h in previous['evidence'].items():assert sha(p)==h
receipt=dict(task='T873',review='PENDING single complete review',E1_previous_banks=previous['evidence'],superseded_blocked_evidence=str(r/f'out/t{c}-blocked-before-t874'),status='PASS_PENDING_SINGLE_REVIEW',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=c,applied=d['commit'],integration_base='integration/me1',branch=subprocess.check_output(['git','branch','--show-current'],cwd=r,text=True).strip(),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),path=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,symbols=syms,E1_receipt=str(source),E1_receipt_sha256=sha(source),E1_evidence_reused=d['evidence'],configuration=config,E1_effective_configuration=d['configuration'],configuration_per_object=configuration,library=json.loads((o/'library.json').read_text()),objects_before=json.loads((o/'before-final.json').read_text()),objects_after=json.loads((o/'after-final.json').read_text()),corpus_rsp=d['corpus_rsp'],corpus_rsp_sha256=d['corpus_rsp_sha256'],corpus_count=466,corpus_gate=json.loads((o/'corpus-gate.json').read_text()),QEMU=json.loads(q.read_text()),ISA=json.loads((o/'isa.json').read_text()),historical=json.loads(historical.read_text()),check_nro='PASS',run_link='PASS',FTP=False,physical_validation=False,limitations=['QEMU uses host runtime with VC mock; no Horizon/GPU/audio physical validation','Inherited70 objects have no historical per-object macro dump; do not infer historical macros from current source'])
(o/'delivery.json').write_text(json.dumps(receipt,indent=2));(stage/f'{target}.receipt.json').write_text(json.dumps(receipt,indent=2));print(c,receipt['sha256'],receipt['status'])
