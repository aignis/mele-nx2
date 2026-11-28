# Verify exact final inputs, negative ABI mixes, and seal objects for E2's clean link.
from pathlib import Path
import hashlib,json,subprocess,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t823/final';base=Path('/home/icasula/e2-t735-nro70-audio-observable');b=base/'runtime/switch/build-70-audio-observable-ME1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(r/'scripts'));from cpu_abi import require,ABI_ID
from check_nro import check_elf
rows=json.loads((out/'corpus.json').read_text());rows+=json.loads((out/'synth.json').read_text()) if len(rows)==465 else []
assert len(rows)==466 and len({Path(x['candidate']).name for x in rows})==466
runtime=json.loads((out/'runtime.json').read_text());objects=runtime['objects'];assert len(objects)==13
for row in rows:
 assert sha(Path(row['input']))==row['input_sha256'] and sha(Path(row['original_object']))==row['original_sha256'] and sha(Path(row['candidate']))==row['sha256']
for row in objects:assert sha(Path(row['object']))==row['sha256'] and sha(Path(row['depfile']))==row['depfile_sha256']
paths=[x['candidate'] for x in rows];rt=[x['object'] for x in objects]
report=require(paths+rt);assert len(report)==479
# Run the same check_nro ELF guard over ld -r combined notes: valid, mixed and old.
abi_tests=[]
for name,inputs,expected in [('new',[paths[0],rt[0]],'PASS'),('mixed',[paths[0],str(b/'guest_context.o')],'FAIL'),('old',[str(b/'guest_context.o')],'FAIL')]:
 dest=out/(name+'-abi.elf')
 subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld','-r','-o',str(dest),*inputs],check=True)
 findings=[f for f in check_elf(dest) if f.name=='cpu-abi'];assert len(findings)==1 and findings[0].verdict==expected,(name,findings)
 abi_tests.append(dict(case=name,verdict=findings[0].verdict,sha256=sha(dest)))
# An individual old/untagged object must also fail the corpus/runtime prelink guard.
for name,inputs in [('old-corpus',[str(Path(rows[0]['original_object']))]),('old-runtime',[str(b/'guest_context.o')]),('untagged-runtime',[str(b/'lift_session.o')])]:
 try:require(inputs)
 except ValueError:abi_tests.append(dict(case=name,verdict='FAIL as required'))
 else:raise AssertionError(name)
# Preserve exact70 response ordering, while changing every CPU object to new ABI3.
rsp=base/'out/70-audio-observable-ME1-objects-lift-elf.rsp';byname={Path(x['candidate']).name:x['candidate'] for x in rows}
(out/'switch-corpus.rsp').write_text(''.join(byname[Path(x).name]+'\n' for x in rsp.read_text().splitlines()))
assert len((out/'switch-corpus.rsp').read_text().splitlines())==466
require([Path(x) for x in (out/'switch-corpus.rsp').read_text().splitlines()]+rt)
# No inherited runtime object with an ABI note is permitted.
all_runtime=[]
for p in sorted(b.glob('*.o')):
 replacement=next((x['object'] for x in objects if x['name']==p.name),None)
 all_runtime.append(dict(name=p.name,path=replacement or str(p),sha256=sha(Path(replacement or p)),replaced=bool(replacement)))
(out/'runtime-inputs.json').write_text(json.dumps(all_runtime,indent=2))
audit=json.loads((out/'audit.json').read_text());assert audit['patterns']=={'x6':886926,'x7':3}
tests={}
for rel in ['context/results.json','hle-final/results.json','boundaries/results.json','indirect/results.json','check-nro-tests.json']:
 p=out/rel;tests[rel]=dict(path=str(p),sha256=sha(p),results=json.loads(p.read_text()))
assert len(tests['context/results.json']['results'])==3
source_hashes={}
for row in objects:
 for token in Path(row['depfile']).read_text().replace('\\\n',' ').split():
  p=Path(token)
  if token.startswith(str(r)+'/') and p.is_file():source_hashes[str(p)]=sha(p)
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
receipt=dict(task='T823 / 77 fixed context',commit=head,base='3e9e0ba68012b6058c02e7ce074ce2d8174004e4',branch='e1/t823-context77',status='READY_FOR_E2_CLEAN_LINK',cpu_abi=ABI_ID.decode(),corpus_objects=466,runtime_replacements=objects,corpus_rsp=str(out/'switch-corpus.rsp'),corpus_rsp_sha256=sha(out/'switch-corpus.rsp'),runtime_inputs=str(out/'runtime-inputs.json'),runtime_inputs_sha256=sha(out/'runtime-inputs.json'),patterns=audit['patterns'],corpus_manifest=str(out/'corpus.json'),tests=tests,abi_tests=abi_tests,source_hashes=source_hashes,original_corpus_unchanged=True,helper_v2_machine_code_unchanged=True,assembly_assertions_enabled=True,NRO_generated=False,FTP=False,limitations=['No physical Switch validation or performance claim','E2 must clean-link exact70 runtime with all 466 ABI3 corpus objects and all 13 replacement runtime objects; validate full ELF/NRO with cpu rsp/runtime check','No PF, indirect75b, HLE76 or sampler changes','Physical SVC/kernel x18 canary not measured; all SVC confined to host and all returning guest boundaries refresh','Bare EL1 exceptions, optional probes and isolated test bridges are excluded; their artifacts cannot be mixed into77'],integration='Use only this corpus rsp; replace all 13 named runtime objects, retain all other70 objects/libraries. Retain original diagnostic lift_diag_block and audio70. Do not reuse any CPU2-tagged object. Run check_nro with --cpu-corpus-rsp and --cpu-runtime on the complete linked ELF/NRO.')
receipt['evidence']={str(p):sha(p) for p in [out/'corpus.json',out/'synth.json',out/'runtime.json',out/'audit.json',out/'abi-tests.json'] if p.exists()}
(out/'delivery.json').write_text(json.dumps(receipt,indent=2));(out/'abi-tests.json').write_text(json.dumps(abi_tests,indent=2));(out/'recipe.json').write_text(json.dumps(dict(base=receipt['base'],compiler='clang-19 armv8.5-a+rcpc / devkitA64 GCC15 cortex-a78c+crypto',commands=['python3 tests/t823/build.py','python3 tests/t823/run_context.py','python3 tests/t823/run_hle.py NEW_OUTPUT /home/icasula/e2-t735-nro70-audio-observable/out/codex-imports/final','python3 tests/t823/run_boundaries.py','python3 tests/t823/run_indirect.py','python3 tests/t823/audit.py','python3 tests/t823/seal.py']),indent=2))
print('SEALED_PASS 466 corpus +13 runtime ABI3; mixed/old/untagged rejected',head)
