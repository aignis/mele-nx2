"""Seal isolated PC evaluation evidence and source snapshots; never promotes or transfers."""
import argparse,hashlib,json,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--summary',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
corpus=json.loads((stage/'corpus-evaluation/results.json').read_text());omissions=json.loads((stage/'corpus-evaluation/actual-omissions.json').read_text());entry=json.loads((stage/'game-entry/results.json').read_text());skip=json.loads((stage/'skipflags/results.json').read_text())
assert corpus['status']=='ASSEMBLED_ABI_V2_NOT_PROMOTED' and omissions['unique_skip_sites']==omissions['reduced_sites']==244949
assert entry['status']=='BOUNDED_ENDPOINTS_MATCH'
links={}
for mode in ['on','off']:
 d=stage/'corpus-evaluation'/mode/'link-ordered';m=json.loads((d/'linked-manifest.json').read_text());policy=json.loads((d/'policy.json').read_text());controls=json.loads((d/'results.json').read_text())
 assert m['status']=='PASS' and m['before']==m['after'] and len(m['cpu_abi'])==468
 assert policy['cpu_abi']=='ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832'
 assert len(controls['controls'])==3 and all(c['ABI_rejected_before_link'] for c in controls['controls'])
 assert h(d/'lift-host')==m['elf']['sha256']
 assert json.loads((stage/f'full-accessor-{mode}.json').read_text())['status']=='PASS'
 links[mode]={'elf':m['elf'],'manifest_sha256':h(d/'linked-manifest.json'),'policy_sha256':h(d/'policy.json'),'LOAD_files':len(m['before']['files']),'archive_members':len(m['before']['members']),'negative_controls':controls['controls']}
 assert json.loads((stage/f'game-function-{mode}/results.json').read_text())['cases']==32
assert (stage/'game-function-on/arm.bin').read_bytes()==(stage/'game-function-off/arm.bin').read_bytes()
source_files=set()
for folder in ['runtime/host','runtime/bare','runtime/switch/source','runtime/switch/test','tools/lifter-cpu','tools/difftest/chunk']:
 for f in (root/folder).rglob('*'):
  if f.is_file() and f.suffix in ['.c','.cpp','.h','.S','.s','.sed','.txt','.go'] and '__pycache__' not in f.parts:source_files.add(f)
for name in ['scripts/evaluate_pfof_corpus.py','scripts/lower_pfof_chunk.py','scripts/check_corpus_flag_omissions.py','scripts/guard_pfof_pc_link.py','scripts/check_pfof_game_entry.py','scripts/check_skipflags_execution.py','scripts/check_runtime_thread_context.py','scripts/check_cpu_chunk.py','scripts/check_guest_accessor_static.py','scripts/prepare_cpu_chunk.py','scripts/cpu_abi.py','scripts/link_guard.py','scripts/link_verify.py','tools/macho_asm_to_elf.py','tools/rewrite_flagm2.py','docs/pfof-corpus-pc-evaluation.md','docs/pfof-skipflags-execution.md','docs/runtime-thread-context-v2.md','PROGRESS.md','runtime/host/Makefile']:
 source_files.add(root/name)
for folder in ['out/lift-gen','out/pd3-gen','out/codex-imports/final']:
 for f in (root/folder).glob('*'):
  if f.is_file() and f.suffix in ['.c','.h']:source_files.add(f)
snapshot=stage/'review-sources';snapshot.mkdir(exist_ok=False);sources={}
for f in sorted(source_files):
 rel=f.relative_to(root);dest=snapshot/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dest);assert h(f)==h(dest)
 sources[rel.as_posix()]={'sha256':h(f),'lf_normalized_sha256':hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest()}
external={}
for name in ['out/pfof-runtime-thread-v4/results.json','out/pfof-runtime-thread-v4/provenance.json','out/pfof-directed-sd-review/build-manifest.json','out/pfof-directed-sd-review/delivery/switch/ME1-PFOF-ABI-SD-8393645b243dd74b.nro']:
 f=root.parents[1]/name;external[name]={'sha256':h(f),'bytes':f.stat().st_size}
(stage/'WORKING_STATE.txt').write_text('COMPLETE FOR INDEPENDENT PC REVIEW. No own build/test processes remain. cfe8461 runtime-thread fix; ce1c6ad executed SkipFlags gate; final corpus construction sources are in review-sources. Both variants and 3 ABI negatives each complete. Not promoted; no Horizon, menu or cycle claim.\n')
report={'status':'PC_EVALUATION_FOR_INDEPENDENT_REVIEW_NOT_PROMOTED','source_base':'ce1c6ad','runtime_thread_fix_commit':'cfe8461','runtime_source_base':'cfe8461','reviewed_emitter_base':'f4350bd','source_snapshot_scope':'current seal-time sources; actual build/linked input identities in the nested manifests','sources':sources,'source_freeze':json.loads((stage/'full-freeze-verification.json').read_text()),'driver':json.loads((stage/'instrumented-driver.json').read_text()),'corpus':{mode:{k:v for k,v in corpus['modes'][mode].items() if k!='rows'} for mode in ['on','off']},'actual_omissions':{k:v for k,v in omissions.items() if k!='rows'},'skipflags_execution':skip['results'],'links':links,'game_entry':entry,'game_function_cases_per_variant':32,'external_evidence':external,'preservation':json.loads((stage/'preservation.json').read_text()),'pending':['independent review before promotion','integrate compatible runtime and corpus together','Horizon','CRT completion and representative menu/game execution','native oracle for whole game entry','LOCK alignment/concurrency','full x87/MMX/MXCSR semantics','dynamic coverage of remaining functions','cycles separately'],'artifact_hashes':{str(f.relative_to(stage)).replace(chr(92),'/'):{'bytes':f.stat().st_size,'sha256':h(f)} for f in stage.rglob('*') if f.is_file() and f.name!='review-manifest.json'}}
(stage/'review-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
summary={k:v for k,v in report.items() if k not in ['sources','artifact_hashes','source_freeze']};summary.update({'evidence_root':str(stage),'manifest_sha256':h(stage/'review-manifest.json'),'source_snapshots':len(sources),'frozen_unchanged_files':len(report['source_freeze']['unchanged_files']),'artifact_count':len(report['artifact_hashes'])})
a.summary.write_text(json.dumps(summary,indent=2)+'\n');print('SEALED_PC_EVALUATION',len(sources),len(report['artifact_hashes']),h(stage/'review-manifest.json'))
