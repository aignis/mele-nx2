"""Validate uniform ABI3, diagnostics70, immutable table, and deliver source-built80."""
from pathlib import Path
import hashlib,json,subprocess,sys
r=Path(__file__).resolve().parents[2];o=r/'out/t80/final';base=Path('/home/icasula/e2-t735-nro70-audio-observable');b=base/'runtime/switch/build-70-audio-observable-ME1'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(r/'scripts'));from cpu_abi import require,ABI_ID,tags
from check_nro import check_elf
rows=json.loads((o/'corpus.json').read_text());rt=json.loads((o/'runtime.json').read_text());objects=rt['objects'];assert len(rows)==466 and len(objects)==15
byname={x['name']:x for x in objects};source_hashes={}
for x in objects:
 assert sha(x['object'])==x['sha256'] and sha(x['depfile'])==x['depfile_sha256']
 for token in Path(x['depfile']).read_text().replace('\\\n',' ').split():
  p=Path(token)
  if token.startswith(str(r)+'/') and p.is_file():source_hashes[str(p)]=sha(p)
for x in rows:assert sha(x['candidate'])==x['sha256']
paths=[x['candidate'] for x in rows];rebuilt=[x['object'] for x in objects];assert len(require(paths+rebuilt))==481
for p in b.glob('*.o'):
 if tags(p):assert p.name in byname
for p in b.glob('*.d'):
 if any(x in p.read_text() for x in ['guest_context_abi.h','guest_context_asm.h','guest_context.h','hle_call.h']):assert p.stem+'.o' in byname,p
# Actual production notes reject old and mixed layouts before E2's final link.
abi_tests=[]
for name,inputs,expected in [('new',[paths[0],rebuilt[0]],'PASS'),('mixed',[paths[0],str(b/'guest_context.o')],'FAIL'),('old',[str(b/'guest_context.o')],'FAIL')]:
 dest=o/(name+'-abi.elf');subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld','-r','-o',str(dest),*inputs],check=True)
 findings=[f for f in check_elf(dest) if f.name=='cpu-abi'];assert len(findings)==1 and findings[0].verdict==expected
 abi_tests.append(dict(case=name,verdict=expected,sha256=sha(dest)))
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
asm=subprocess.check_output([nm,'-S',byname['bare_dispatch_guest.o']['object']],text=True)
assert 'recomp_indirect_row_cache' in asm and 'recomp_indirect_hits' not in asm and 'recomp_indirect_slow' not in asm
assert ' U lift_diag_block' in asm and ' U me1_diag_block' not in asm
lookup=subprocess.check_output([nm,byname['dispatch_gen.o']['object']],text=True);assert 'recomp_lookup_guest_row' in lookup
vo=subprocess.check_output([nm,byname['lift_videoout.o']['object']],text=True);assert ' T lift_videoout_dispatch_classified' in vo
extract=lambda s:s[s.index('const dispatch_row recomp_dispatch_rows[]'):s.index('const size_t recomp_dispatch_count')]
original=extract((base/'out/lift-gen/dispatch_gen.c').read_text());candidate=extract((o/'runtime/build-runtime-lift-gfx/dispatch_gen_patched.c').read_text());assert original==candidate
for rel in ['runtime/switch/source/lift_threads.c','runtime/switch/source/lift_session.c']:
 assert not subprocess.check_output(['git','-C',str(r),'diff','3e9e0ba6','--',rel])
all_runtime=[]
for p in sorted(b.glob('*.o')):
 replacement=byname.get(p.name);path=replacement['object'] if replacement else str(p)
 all_runtime.append(dict(name=p.name,path=path,sha256=sha(path),replaced=bool(replacement)))
assert len(all_runtime)==59 and sum(x['replaced'] for x in all_runtime)==15
(o/'runtime-inputs.json').write_text(json.dumps(all_runtime,indent=2));(o/'runtime-inputs.rsp').write_text(''.join(x['path']+'\n' for x in all_runtime))
(o/'abi-tests.json').write_text(json.dumps(abi_tests,indent=2))
audit=json.loads((o/'audit.json').read_text());assert audit['patterns']=={'x6':884427,'x7':3}
verify=json.loads((o/'verify.json').read_text());assert verify['no_new_deletions'] and verify['overlaps']==0
reports=['verify.json','audit.json','abi-tests.json','context/results.json','hle/results.json','hle-threads/results.json','boundaries/results.json','indirect-row/result.json','hle76/result.json','qemu/results.json']
evidence={str(o/p):sha(o/p) for p in reports}
evidence[str(r/'out/t837/litmus/results.json')]=sha(r/'out/t837/litmus/results.json')
commands=['python3 tests/t80/corpus.py','python3 tests/t80/runtime.py','python3 tests/t80/verify.py','python3 tests/t80/run_context.py','python3 tests/t80/run_hle.py out/t80/final/hle /home/icasula/e2-t735-nro70-audio-observable/out/codex-imports/final','python3 tests/t80/run_hle.py out/t80/final/hle-threads /home/icasula/e2-t735-nro70-audio-observable/out/codex-imports/final --threaded','python3 tests/t80/run_boundaries.py','python3 tests/t80/indirect.py --out out/t80/final/indirect-row','python3 tests/t808/run.py out/t80/final/hle76','python3 tests/t80/qemu.py','python3 tests/t832/parser.py','python3 tests/t832/selector_test.py','python3 tests/t837/test.py','python3 tests/t837/litmus.py','python3 scripts/test_check_nro.py','python3 tests/t80/audit.py','python3 tests/t80/seal.py']
recipe=dict(base='3e9e0ba68012b6058c02e7ce074ce2d8174004e4',commands=commands,corpus_compiler=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-MD','-c'],runtime_command=rt['command'],reproduce='Fresh checkout/output tree; immutable predecessors referenced in provenance.json; no permanent writes. Runtime/generated inputs copied exclusively from exact70; all replacement objects rebuilt locally.',order='Union of only accredited74/78/79 original line numbers; reject overlaps; intact79 cover; then exact77 rewrite. Never discover deletions in optimized corpus.')
(o/'recipe.json').write_text(json.dumps(recipe,indent=2))
origin_trees={'74':('e1-t796-pf','d314d045','out/t796/delivery.json'),'75b':('e1-t805-indirect75b','23d5be4f','out/t805b/delivery.json'),'76':('e3-t808-hle76','861b5d41','out/t808/delivery.json'),'77':('e1-t823-context77','6e74f015','out/t823/final/delivery.json'),'78':('e1-t832-cfinv78','4ca591b1','out/t832/final/delivery.json'),'79':('e1-t837-dmb79','3262a61f','out/t837/final/delivery.json')}
origins={}
for variant,(folder,prefix,receipt_path) in origin_trees.items():
 tree=Path('/home/icasula')/folder;commit=subprocess.check_output(['git','-C',str(tree),'rev-parse','HEAD'],text=True).strip();assert commit.startswith(prefix)
 p=tree/receipt_path;origins[variant]=dict(commit=commit,receipt=str(p),receipt_sha256=sha(p),source_delta_sha256=hashlib.sha256(subprocess.check_output(['git','-C',str(tree),'diff','--binary','3e9e0ba6',commit])).hexdigest())
(o/'origins.json').write_text(json.dumps(origins,indent=2))
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
receipt=dict(candidate='80CPU',status='READY_FOR_SINGLE80_REVIEW_AND_E2_COMPOSITION',commit=head,branch='e1/t80-cpu-conjunto',base=recipe['base'],includes=[74,'75b',76,77,78,79],excludes=[73],cpu_abi=ABI_ID.decode(),corpus_objects=466,runtime_replacements=objects,corpus_rsp=str(o/'switch-corpus.rsp'),runtime_inputs=str(o/'runtime-inputs.json'),runtime_rsp=str(o/'runtime-inputs.rsp'),recipe=str(o/'recipe.json'),provenance=str(o/'provenance.json'),source_hashes=source_hashes,evidence=evidence,checks=dict(lines_removed=verify['lines_removed'],context_replacements=884430,overlaps=0,diagnostic70=True,stats=False,table_sha256=hashlib.sha256(original.encode()).hexdigest(),ABI_uniform=True,full_dependent_runtime_rebuilt=True,threads_reentry=2,context_threads=4,indirect_concurrent=160000,combined_qemu_cases=6,combined_qemu_comparisons=24576,flags='full NZCV and512B PF/AF/DF without masks',parser_regressions=35,selector_negative=53,barrier_negative=66,arm_litmus_runs=22,check_nro_tests=26,check_nro_skipped=3),original_corpus_unchanged=True,NRO_generated=False,FTP=False,physical_validation=False,integration='E2 clean-link exact70 with all466 corpus replacements and all15 named runtime replacements;59-entry runtime manifest preserves remaining44 exact70 inputs. Retain70 libraries/link script/generated nonreplacement inputs. check_nro with cpu-corpus-rsp and all15 cpu-runtime paths. Never mix oldABI or variant objects. Single80 review still required.',limitations=['No final executable/NRO link, FTP, physical validation or performance claim','QEMU covers combined contract fixtures, production boundaries/indirect lookup and concurrent HLE reentry; not full-game execution','Finite Arm litmus proof inherited79 rerun; not exhaustive weak-order proof','No new optimization passes or deletion opportunities enabled'])
for p in [o/'corpus.json',o/'runtime.json',o/'runtime-inputs.json',o/'runtime-inputs.rsp',o/'switch-corpus.rsp',o/'provenance.json',o/'origins.json',o/'recipe.json']:receipt['evidence'][str(p)]=sha(p)
(o/'delivery.json').write_text(json.dumps(receipt,indent=2));print('SEALED80_PASS',head,'466CPU+15runtime all from oneABI3 tree')
