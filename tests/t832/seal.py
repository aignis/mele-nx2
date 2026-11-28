"""Hash seal the already verified artifacts; no NRO, link, FTP or permanent writes."""
from pathlib import Path
import json,sys,hashlib,subprocess,collections
r=Path(__file__).resolve().parents[2];out=r/'out/t832/final';base=Path('/home/icasula/e2-t735-nro70-audio-observable');b=base/'runtime/switch/build-70-audio-observable-ME1'
sys.path.insert(0,str(r/'scripts'));from cpu_abi import require,ABI_ID
from elf import sections
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=json.loads((out/'corpus.json').read_text());assert len(rows)==466
assert len({x['name'] for x in rows})==466
summary=[]
for x in rows:
 assert sha(Path(x['input']))==x['input_sha256'];assert sha(Path(x['local']))==x['input_sha256']
 assert sha(Path(x['original_object']))==x['original_sha256']
 assert sha(Path(x['candidate']))==x['sha256']
 assert sha(Path(x['candidate_source']))==x['source_sha256']
 assert x['independent_verification'] and x['base_text_relocations'] and x['abi_unchanged']
 before=Path(x['local']).read_text().splitlines(keepends=True);deleted={a['line']-1 for a in x['deletions']}
 assert all(before[i].partition('//')[0].strip()=='cfinv' for i in deleted)
 assert ''.join(s for i,s in enumerate(before) if i not in deleted)==Path(x['candidate_source']).read_text()
 # With no internal alignment directives, every removal is one A64 instruction.
 old=sections(Path(x['original_object']));new=sections(Path(x['candidate']))
 assert len(old['.text'])-len(new['.text'])==4*len(deleted),x['name']
 summary.append({'source':x['name'],'cfinv_before':x['cfinv_before'],'removed':len(deleted),'independent_verified':True})
runtime=[{'name':p.name,'path':str(p),'sha256':sha(p),'replaced':False} for p in sorted(b.glob('*.o'))]
assert len(runtime)==59
(out/'runtime-inputs.json').write_text(json.dumps(runtime,indent=2))
notes=[x['path'] for x in runtime if sections(Path(x['path'])).get('.me1.cpuabi')]
abi_report=require([x['candidate'] for x in rows]+notes)
recovered=[x for x in rows if Path(x['input']).name in ('code_185.s','code_212.s','code_426.s','code_463.s','code_464.s')];assert len(recovered)==5
synth=next(x for x in rows if x['name']=='guest_modules_synth.s')
assert not synth['deletions'] and synth['cfinv_before']==0
qemu=json.loads((r/'out/t832/qemu/results.json').read_text());assert qemu['pass'] and qemu['threads']==2 and qemu['negative_wrong_ADC32_CFINV_detected']
pf=json.loads((r/'out/t832/pf74-unchanged.json').read_text());assert pf['pass'] and len(pf['sources'])==460
selector=json.loads((r/'out/t832/selector.json').read_text());assert selector['pass'] and selector['negatives']==53
assert len(json.loads((r/'out/t832/parser.json').read_text()))==35
(out/'audit.json').write_text(json.dumps({'sources':summary,'removed':sum(x['removed'] for x in summary),'cfinv_before':sum(x['cfinv_before'] for x in summary),'synth':synth,'five_recovered':[{'source':x['name'],'path':x['input'],'sha256':x['input_sha256'],'removed':len(x['deletions'])} for x in recovered],'abi_objects_checked':len(abi_report),'pf_af_barriers_abi_preserved':'Byte-exact deletion of only full CFINV lines; uniform original CPU2 ABI notes; source remains otherwise identical','independent_verifier':'tests/t832/verify.py own lexer + forward all-path proof, no optimizer imports','no_GPL_CarryDead_code_copied':'Own must-overwrite implementation; existing frozen emitter used only to generate identified test fixture'},indent=2))
recipe=json.loads((out/'recipe.json').read_text());recipe['reproduce']=[cmd for cmd in recipe['reproduce'] if cmd not in ('python3 tests/t832/emit.py','python3 tests/t832/pf.py')];recipe['reproduce'].insert(2,'python3 tests/t832/emit.py');recipe['reproduce'].insert(0,'python3 tests/t832/pf.py');
if 'python3 tests/t832/positives.py' not in recipe['reproduce']:recipe['reproduce'].insert(recipe['reproduce'].index('python3 tests/t832/run.py'),'python3 tests/t832/positives.py')
(out/'recipe.json').write_text(json.dumps(recipe,indent=2))
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
evidence=[out/'corpus.json',out/'audit.json',out/'runtime-inputs.json',out/'recipe.json',r/'out/t832/qemu/results.json',r/'out/t832/qemu/provenance.json',r/'out/t832/qemu/mutant.log',r/'out/t832/parser.json',r/'out/t832/selector.json',r/'out/t832/pf74-unchanged.json',r/'out/t832/emitter-source.json',r/'out/t832/positive-fixtures.json']
receipt={'task':'T832','candidate':'78 CFINV dead','status':'READY_FOR_E2_CLEAN_LINK','commit':head,'branch':'e1/t832-cfinv78','base':'3e9e0ba68012b6058c02e7ce074ce2d8174004e4','objects':466,'removed_CFINV':sum(len(x['deletions']) for x in rows),'corpus_rsp':str(out/'switch-corpus.rsp'),'corpus_rsp_sha256':sha(out/'switch-corpus.rsp'),'cpu_abi':ABI_ID.decode(),'runtime_replacements':0,'runtime_abi_inputs':notes,'runtime_inputs':str(out/'runtime-inputs.json'),'manifest':str(out/'corpus.json'),'recipe':str(out/'recipe.json'),'tests':{'qemu_cases':len(qemu['cases']),'qemu_threads':2,'qemu_iterations_per_case_per_thread':2048,'real_ADC32_negative_detected':True,'opaque_cfg_regressions':35,'selector_negative_regressions':53,'PF_regressions':11,'PF74_sources_identical':460},'evidence':{str(p):sha(p) for p in evidence},'code_hashes':{str(p.relative_to(r)):sha(p) for p in [r/'tools/cfinv_dead.py',r/'tests/t832/verify.py',r/'tests/t832/corpus.py',r/'tests/t832/run.py']},'integration':'Clean-link exact70 with this466-object corpus rsp; retain every runtime/library/input from70, including helper v2 and diagnostic/audio paths. No PF/75b/76/77 applied. Run check_nro with CPU corpus rsp and exact70 runtime arguments.','limitations':['No NRO/link/FTP performed','No physical Switch verification or performance claim','ADC16 absent in all466 inputs including five recovered: exact frozen-emitter fixture, not a real game block','LAHF/SAHF/PUSHF/POPF labelled architecture contracts, not real game blocks','QEMU compares original/candidate defined flags without PF/AF masks; no claim to validate every x86 semantic of the baseline']}
(out/'delivery.json').write_text(json.dumps(receipt,indent=2))
print('SEALED PASS',head,'objects466, CFINV removed',receipt['removed_CFINV'])
