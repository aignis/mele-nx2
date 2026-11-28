"""Seal reviewable E2 delivery after all gates; hash-check permanent inputs again."""
from pathlib import Path
import json,hashlib,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t796'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((OUT/'corpus-manifest.json').read_text());objs=json.loads((OUT/'objects.json').read_text());linked=json.loads((OUT/'linked70.json').read_text())
assert len(manifest)==len(objs)==460 and len(linked)==465
for row in manifest:
 p=Path(row['input']);assert sha(p)==row['input_sha256'];q=Path(row['output']);assert sha(q)==row['output_sha256']
 lines=p.read_text().splitlines(keepends=True);deleted=set()
 for a in row['deletions']:
  assert not a['live_out'] & ((1<<32)|(1<<4)|(1<<6)|(1<<16))
  for line in a['deleted_lines']:
   s=lines[line-1];assert '#0x9d]' not in s and 'nzcv' not in s and 'dmb ' not in s and 'w5' not in s
   deleted.add(line-1)
 assert ''.join(l for i,l in enumerate(lines) if i not in deleted)==q.read_text()
for row in objs:
 assert sha(Path(row['original_object']))==row['original_sha256'];assert sha(Path(row['candidate']))==row['candidate_sha256']
for row in json.loads((OUT/'retained-inputs.json').read_text()):assert sha(Path(row['path']))==row['sha256']
diff=json.loads((OUT/'differential/results.json').read_text());assert diff['fixture_differential_pass'] and all(x['idempotent'] for x in diff['cases'])
sys.path.insert(0,str(ROOT/'tools'))
from pf_dead import rewrite_pf
for case in diff['cases']:
 name=case['case']+'.S'
 original=(OUT/'fixtures'/name).read_text();candidate=(OUT/'fixture-candidate'/name).read_text();second=(OUT/'fixture-second'/name).read_text()
 assert rewrite_pf(original)[0]==candidate and rewrite_pf(candidate)[0]==second
(OUT/'fixture-current-pass.json').write_text(json.dumps({'cases':len(diff['cases']),'current_pass_output_identical_to_QEMU_tested_bytes':True}))
assert len(json.loads((OUT/'positive/results.json').read_text()))==2
assert len(json.loads((OUT/'real-readers/results.json').read_text()))==5
head=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
receipt={'task':'T796 / 74PF','commit':head,'base':'3e9e0ba68012b6058c02e7ce074ce2d8174004e4','fixture_commit':'4e52e90bea90644a522b0d3c664e22b8bd0a207c','worktree':str(ROOT),'branch':'e1/t796-pf','rsp':str(OUT/'switch-corpus.rsp'),'rsp_sha256':sha(OUT/'switch-corpus.rsp'),'objects':460,'retained_inputs':6,'removed_templates':sum(len(r['deletions']) for r in manifest),'removed_instructions':sum(len(a['deleted_lines']) for r in manifest for a in r['deletions']),'checks':['exact70 helper','exact70 linked machine code','original B1 text+executable relocations reproduced','CPU ABI sections unchanged','permanent inputs rehashed unchanged','39 fixture QEMU differential, native oracle, negatives','independent second pass idempotence','2 positive deletion QEMU cases plus adversarial CFG','5 exact emitted reader QEMU cases','deletion-only full-corpus audit'],'evidence':{p.name:sha(p) for p in [OUT/'corpus-manifest.json',OUT/'objects.json',OUT/'linked70.json',OUT/'build.json',OUT/'helper70.json',OUT/'source-readers.json',OUT/'retained-inputs.json',OUT/'differential/results.json',OUT/'positive/results.json',OUT/'real-readers/results.json',OUT/'fixture-current-pass.json']},'integration':'Use exact70 runtime and this SWITCH_CORPUS_RSP only; no indirect optimization or runtime change','limitations':['No NRO linked or uploaded','No physical Switch validation or performance claim','LAHF/SAHF/PUSHF/POPF absent in 460 available sources; contract fixtures only','Five code objects without preserved sources and guest_modules_synth.o retained unchanged','Context helper equivalence assumes valid production TLS; Linux QEMU uses production Linux TLS branch'],'reproduction_note':'Run in a fresh worktree/output directory; corpus.py refuses existing output', 'reproduce':['python3 tests/pf/verify70.py','python3 tests/pf/run.py --out out/t796/fixtures','python3 tools/rewrite_flagm2.py --dead-pf out/t796/fixtures out/t796/fixture-candidate','python3 tools/rewrite_flagm2.py --dead-pf out/t796/fixture-candidate out/t796/fixture-second','python3 tests/pf/run.py --out out/t796/differential --candidate out/t796/fixture-candidate --second-pass out/t796/fixture-second','python3 tests/pf/pass_test.py out/t796','python3 tests/pf/readers.py','python3 tests/pf/corpus.py /home/icasula/me1-permanent/switch-two-core-corpus/b1/sources out/t796/corpus-final2','python3 tests/pf/build.py','python3 tests/pf/linked.py','python3 tests/pf/seal.py']}
(OUT/'delivery.json').write_text(json.dumps(receipt,indent=2));print('sealed PASS',head)
