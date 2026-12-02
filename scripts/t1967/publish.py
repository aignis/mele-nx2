"""Publish reviewable metadata only; artifacts and translated sources stay in out/."""
from pathlib import Path
import json,subprocess,hashlib,shutil,datetime
r=Path(__file__).resolve().parents[2];o=Path('V:/masseffect/me1-sw2/out/t1967');m=r/'metadata/t1967';m.mkdir(parents=True,exist_ok=True)
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip()
d=json.loads((o/'receipt.json').read_text());baseline=json.loads((o/'baseline-calls.json').read_text());binding=json.loads((o/'eight-source-object-binding.json').read_text());gate=json.loads((o/'corpus-call-gate.json').read_text());tests=json.loads((o/'gate-tests.json').read_text())
assert gate['pass_zero_calls'] and d['guest_symbols']==75320 and binding['status']=='PASS_CODE_AND_RELOCATIONS'
assert baseline['pf_bridge_calls']==245258 and baseline['corpus_calls']==245257
scripts={}
(o/'tools').mkdir(exist_ok=True)
for p in (r/'scripts/t1967').glob('*.py'):
 blob=subprocess.check_output(['git','show',commit+':scripts/t1967/'+p.name],cwd=r);actual=p.read_bytes().replace(b'\r\n',b'\n');assert actual==blob,p
 (o/'tools'/p.name).write_bytes(blob);scripts[p.name]=dict(commit=commit,blob_sha256=hashlib.sha256(blob).hexdigest())
d.update(preparation_base_commit='81575e604c40558178c1f7ef52dd61b8a2e51861',integration_note='Prepared before F0 consolidation; cherry-pick only task commits into F0, preserving its runtime and link configuration.',recipe_commit=commit,recipe_repository='https://github.com/aignis/mele-nx2.git',scripts=scripts,base133_receipt_sha256=h(o.parent/'t1955-base133/receipt.json'),source_binding=binding,corpus_gate=gate,gate_tests=tests,baseline_gate={k:v for k,v in baseline.items() if k!='hits'},final_elf_gate_pending=True)
d['integration_recipe']=['Replace each exact input_object entry with its object path in rows; preserve original link order and all non-corpus inputs from F0. Do not mix the old 466 corpus objects with the replacement corpus.', 'Run python3 out/t1967/tools/verify_elf.py FINAL_UNSTRIPPED_F1.elf --json out/t1967/final-elf-gate.json; expected exit 0 and pf_bridge_calls=0. This criterion is still OPEN.', '133 has exactly one additional runtime bl pf_bridge, in bare_guest_call callback trampoline. E2 must remove this certified runtime hook in its effective F0 source; corpus-only replacement cannot satisfy whole-ELF zero.', 'Run F1 guest bank, startup and normal NRO gates; retain guest coverage 75320 entries. No physical or whole-game correctness claim here.']
d['limits'].append('compile_with_receipt.py absent in inspected integration/me1 and canonical tree; per-command generated-source/compiler/object receipts provided instead; not a global provenance PASS.')
(o/'receipt.json').write_text(json.dumps(d,indent=2)+'\n');(m/'receipt.json').write_bytes((o/'receipt.json').read_bytes())
print('metadata receipt',h(m/'receipt.json'),'objects',len(d['rows']),'final criterion OPEN')
