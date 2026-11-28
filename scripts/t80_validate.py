from pathlib import Path
import json,hashlib,subprocess,sys,shlex
r=Path(__file__).resolve().parents[1];o=r/'out/t80';b=r/'runtime/switch/build-80-cpu-combined-ME1'
e=Path('/home/icasula/e1-t80-cpu-conjunto/out/t80/final/delivery.json');d=json.loads(e.read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p,h in d['evidence'].items():assert sha(p)==h
for p,h in d['source_hashes'].items():assert sha(p)==h
assert d['checks']['diagnostic70'] and not d['checks']['stats'] and d['includes']==[74,'75b',76,77,78,79]
assert json.loads((o/'before-final.json').read_text())==json.loads((o/'after-final.json').read_text())
rows=json.loads(Path(d['runtime_inputs']).read_text());assert len(rows)==59
for x in rows:assert sha(x['path'])==x['sha256']==sha(b/x['name'])
sys.path.insert(0,str(r/'scripts'));from cpu_abi import require
corpus=shlex.split(Path(d['corpus_rsp']).read_text());runtime=[str(b/x['name']) for x in d['runtime_replacements']];assert len(runtime)==15
require(corpus+runtime)
old='/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1/guest_context.o'
try:require(corpus+[old])
except ValueError:pass
else:raise AssertionError('ABI2 mix accepted')
# Check every installed depfile referencing the guest ABI against replacement set.
names={x['name'] for x in d['runtime_replacements']};dependencies={}
for p in b.glob('*.d'):
 text=p.read_text();hits=[h for h in ['guest_context.h','guest_context_abi.h','guest_context_asm.h','hle_call.h'] if h in text]
 if hits:
  assert p.with_suffix('.o').name in names,(p,hits)
  dependencies[p.name]=hits
controls={}
for p in Path('/home/icasula/nro-staging-20261127').glob('*.nro'):controls[str(p)]=sha(p)
(o/'contract.json').write_text(json.dumps(dict(base=d['base'],applied=d['commit'],checks=d['checks'],ABI3_dependents=dependencies,ABI2_mix_rejected=True,controls=controls,E1_receipt=str(e),E1_receipt_sha256=sha(e),E1_evidence=d['evidence'],runtime=rows),indent=2))
cmd=['python3',str(r/'scripts/check_nro.py'),'/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a',str(b/'80-cpu-combined-ME1-nx2.elf'),str(r/'runtime/switch/80-cpu-combined-ME1.nro'),'--cpu-corpus-rsp',d['corpus_rsp'],'--cpu-runtime',*runtime]
with (o/'validate.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
with (o/'run-link.json').open('w') as f:subprocess.run(['python3',str(r/'scripts/t149_check_run_logs.py'),'--elf',str(b/'80-cpu-combined-ME1-nx2.elf')],stdout=f,check=True)
print('VALIDATION_PASS')
