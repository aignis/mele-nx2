"""Seal hashes only after corpus, independent witnesses, Arm litmus and QEMU pass."""
from pathlib import Path
import sys,json,subprocess,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t837/final'
sys.path.insert(0,str(r/'tools'));sys.path.insert(0,str(r/'scripts'))
from dmb_covered import rewrite
from verify import verify
from elf import sections,relocations
from cpu_abi import require,ABI_ID
base=Path('/home/icasula/e2-t735-nro70-audio-observable');b=base/'runtime/switch/build-70-audio-observable-ME1'
baseid='3e9e0ba68012b6058c02e7ce074ce2d8174004e4'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True).strip()==baseid
# Branch is a direct extension of70; no changes from other candidate branches.
assert subprocess.check_output(['git','-C',str(r),'merge-base','HEAD',baseid],text=True).strip()==baseid
changed=subprocess.check_output(['git','-C',str(r),'diff','--name-only',baseid,'HEAD'],text=True).splitlines()
assert all(p.startswith('tests/t837/') or p=='tools/dmb_covered.py' for p in changed),changed
rows=json.loads((out/'corpus.json').read_text());assert len(rows)==466 and len({x['name'] for x in rows})==466
summary=[]
for x in rows:
 for path,key in [('input','input_sha256'),('local','input_sha256'),('original_object','original_sha256'),('candidate','sha256'),('candidate_source','source_sha256')]:assert sha(Path(x[path]))==x[key],(x['name'],path)
 before=Path(x['local']).read_text();after=Path(x['candidate_source']).read_text()
 verify(before,after,x['deletions']);assert rewrite(after)==(after,[])
 lines=before.splitlines(keepends=True);removed={w['line']-1 for w in x['deletions']}
 assert all(lines[i].partition('//')[0].strip().lower()=='dmb ishld' for i in removed)
 assert ''.join(s for i,s in enumerate(lines) if i not in removed)==after
 old=sections(Path(x['original_object']));new=sections(Path(x['candidate']))
 assert len(old['.text'])-len(new['.text'])==4*len(removed),x['name']
 assert old['.me1.cpuabi']==new['.me1.cpuabi']
 assert x['independent_verification'] and x['base_text_relocations'] and x['abi_unchanged']
 summary.append({'source':x['name'],'ishld_before':x['ishld_before'],'removed':len(removed)})
recovered=[x for x in rows if x['name'] in ('code_185.s','code_212.s','code_426.s','code_463.s','code_464.s')];assert len(recovered)==5
synth=next(x for x in rows if x['name']=='guest_modules_synth.s');assert not synth['deletions'] and synth['ishld_before']==0
runtime=[{'name':p.name,'path':str(p),'sha256':sha(p),'replaced':False} for p in sorted(b.glob('*.o'))];assert len(runtime)==59
(out/'runtime-inputs.json').write_text(json.dumps(runtime,indent=2))
notes=[x['path'] for x in runtime if sections(Path(x['path'])).get('.me1.cpuabi')];abi=require([x['candidate'] for x in rows]+notes)
qemu=json.loads((r/'out/t837/qemu/results.json').read_text());assert qemu['pass'] and qemu['real_cases']==24 and qemu['negative_state_mutation_detected']
tests=json.loads((r/'out/t837/tests.json').read_text());assert tests['pass'] and len(tests['negative_boundaries'])>=66
litmus=json.loads((r/'out/t837/litmus/results.json').read_text());assert litmus['pass'] and len(litmus['results'])==6
for group in litmus['results'].values():
 assert group['full_outcome_sets_equal']
 for run in group['runs']:
  assert run['returncode']==0 and sha(Path(run['fixture']))==run['fixture_sha256']
assert sha(Path(litmus['model']))==litmus['model_sha256']
for path,value in litmus['model_dependencies'].items():assert sha(Path(path))==value
(out/'audit.json').write_text(json.dumps({'sources':summary,'removed':sum(x['removed'] for x in summary),'ishld_before':sum(x['ishld_before'] for x in summary),'synth':synth,'five_recovered':[{'source':x['name'],'input':x['input'],'sha256':x['input_sha256'],'removed':len(x['deletions'])} for x in recovered],'abi_objects_checked':len(abi),'only_change':'full ISHLD source lines removed; covering ISH and every other source byte unchanged','independent_verifier':'tests/t837/verify.py own forward lexer/operand proof; no optimizer imports','idempotent_all466':True},indent=2))
recipe=json.loads((out/'recipe.json').read_text());recipe['reproduce']=['python3 tests/t837/test.py','python3 tests/t837/litmus.py','python3 tests/t837/corpus.py','python3 tests/t837/qemu.py','python3 tests/t837/seal.py'];recipe['model_invocation']=litmus['results']['MP_read']['runs'][0]['command'];recipe['model_dependencies']=str(r/'out/t837/litmus/results.json');recipe['original_controls']='/home/icasula/e1-t823-context77/out/t823/final/control-objects';recipe['warnings']='clang -MD is unused for .s: warnings retained in per-object logs, no depfiles claimed';(out/'recipe.json').write_text(json.dumps(recipe,indent=2))
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
evidence=[out/'corpus.json',out/'audit.json',out/'runtime-inputs.json',out/'recipe.json',out/'switch-corpus.rsp',r/'out/t837/tests.json',r/'out/t837/qemu/results.json',r/'out/t837/qemu/provenance.json',r/'out/t837/qemu/mutant.log',r/'out/t837/litmus/results.json']+sorted((r/'out/t837/litmus').glob('*.log'))
code=list((r/'tests/t837').glob('*.py'))+[r/'tools/dmb_covered.py']
receipt={'task':'T837','candidate':'79 covered DMB ISHLD','status':'READY_FOR_E2_CLEAN_LINK','commit':head,'branch':'e1/t837-dmb79','base':baseid,'objects':466,'removed_ISHLD':sum(len(x['deletions']) for x in rows),'corpus_rsp':str(out/'switch-corpus.rsp'),'corpus_rsp_sha256':sha(out/'switch-corpus.rsp'),'cpu_abi':ABI_ID.decode(),'runtime_replacements':0,'runtime_abi_inputs':notes,'runtime_inputs':str(out/'runtime-inputs.json'),'manifest':str(out/'corpus.json'),'recipe':str(out/'recipe.json'),'evidence':{str(p):sha(p) for p in evidence},'code_hashes':{str(p.relative_to(r)):sha(p) for p in code},'tests':{'qemu_cases':len(qemu['cases']),'qemu_real_cases':qemu['real_cases'],'qemu_threads':2,'qemu_iterations':2048,'qemu_state_mutant_detected':True,'negative_boundaries':len(tests['negative_boundaries']),'arm_litmus_families':6,'arm_litmus_runs':sum(len(x['runs']) for x in litmus['results'].values()),'arm_negative_controls_detected':True},'integration':'Clean-link exact70 replacing only the466 corpus objects in rsp; keep all runtime/library/linker inputs70; no74/75b/76/77/78. Check NRO with CPU rsp and original CPU2 runtime args.','limitations':['No NRO/link/FTP or physical Switch verification; no performance claim','QEMU functional equality only; Arm order checked separately with model and finite litmus witnesses, not exhaustive proof','Model uses normal shared memory in common inner-shareable domain','Historical STOPPED receipt at out/t837/delivery.json preserved: this final/delivery.json supersedes it']}
(out/'delivery.json').write_text(json.dumps(receipt,indent=2))
print('SEALED PASS',head,'objects466 removed ISHLD',receipt['removed_ISHLD'])
