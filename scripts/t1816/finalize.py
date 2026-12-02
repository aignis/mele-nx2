"""Final diagnostic composition package; no linking or FTP."""
from pathlib import Path
import hashlib,json,datetime,shutil
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/fast-memcmp';I=R/'out/night-20261201/I02-quota-native';B=Path('/tmp/me1-build/t1816')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
required=['off-reproduction.json','lift_dispatch.o.receipt.json','lift_dispatch.o.isa.json','selector-results.json','history-results.json','paired-results.json','savedata-contract-recipe.json','savedata-extraction.json','savedata-results.json','body-sanitize-results.json','mutant-results.json','paired-terminal.log','header-normalization.json']
for x in ['selector-results.json','history-results.json','paired-results.json','body-sanitize-results.json']:assert read(O/x)['returncode']==0
assert all(x['returncode']==0 for x in read(O/'savedata-results.json'));assert len(read(O/'mutant-results.json'))==5 and all(x['rejected'] for x in read(O/'mutant-results.json'))
receipt=read(O/'lift_dispatch.o.receipt.json');assert receipt['object']['sha256']==sha(O/'lift_dispatch.o')
for row in receipt['sources']+receipt['headers']:assert row['sha256_before']==row['sha256_after']==row['git_blob_sha256']
original=read(O/'compose-recipe.json');assert original['source_inverse_exact'] and original['all_other_545_entries_identical']
# Preserve mutable temp mutant inputs, not executable binaries, as reproducible evidence.
md=O/'mutant-inputs';md.mkdir(exist_ok=True)
for p in B.iterdir():
 if p.name in ['sign-extension.c','bounds.c','nzcv.S','memcmp-tag.c','enable-all-tier2.c','history.c']:shutil.copy2(p,md/p.name)
providers={Path(x['path']).name:x for x in read(I/'frozen-inputs.json')}
bank_sources=[Path('/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c'),Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_fast_libc.c'),Path('/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source/sw_trampoline.S'),Path('/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source/lift_terminal_record.c'),Path('/home/icasula/e1-t1446-terminal-runtime/runtime/bare/guest_call.S'),Path('/home/icasula/e1-t1446-terminal-runtime/runtime/bare/guest_context.c'),Path('/home/icasula/e1-t1446-terminal-runtime/runtime/bare/guest_context.S')]
assert sha(bank_sources[0])=='ea1336064d3c4599c9d439f1a2c5ec137f0e7e2c5842a328f65c403c4b21e58f';assert sha(bank_sources[1])=='3ed2f842a5fface03d774660652a2e074ed3193886488a7e9295552466d55367';assert sha(bank_sources[2])=='ea20f18cefdbdd6a1980371d93b9f380bf7ef9cf85fa48f6f6e1756a7ab5f303'
binding=dict(production_providers={k:providers[k] for k in ['lift_dispatch.o','lift_fast_libc.o','sw_trampoline.o','lift_terminal_record.o','sw_libc_shims.o','bare_dispatch_guest.o']},bank_sources={str(p):sha(p) for p in bank_sources},fixture_sources={str(p.relative_to(H)):sha(p) for p in H.iterdir() if p.suffix in ['.c','.S','.py']},external_headers=read(O/'external-headers.json'),source_object_limit='OFF dispatch reproduced exactly; unchanged source-to-object provenance of other inherited providers remains partial, not rebuilt')
(O/'bank-binding.json').write_text(json.dumps(binding,indent=2)+'\n');required.append('bank-binding.json')
r=original
for k in ['blocker','needs','remaining']:r.pop(k,None)
r.update(status='READY_FOR_DIAGNOSTIC_COMPOSITION',objects_ready=True,candidate_validated=True,objects=[r['substitution'][0]['after']],classification='PARTIAL_DIAGNOSTIC',global_pass=False,parent_verification_sha256=sha(I/'verification.json'),evidence={name:sha(O/name) for name in required},bank_summary=dict(paired_checks=144174,callbacks=2,nested_reentry=1,sequential_native_TLS_owners=2,guards=140,gates=5,mutants_rejected=5,asan_ubsan_body_pairs=71979,savedata_contention=True,history_veto=True,actual_terminal_metadata=True),activation='ME1_FAST_MEMCMP exactly 1 before existing lift_patch_imports; absent/other values OFF; no UI/startup changes; ME1_FAST_TIER2 remains independent',limitations=['No NRO link or FTP; no physical validation, frequency, FPS or stability claim','Linux/QEMU adaptation uses real production dispatcher, libc bodies, trampoline, terminal recorder and callback assembly; fixture depth/slot and unrelated video/equeue/math/GNM adapters do not validate production scheduler behavior','Savedata bounded extraction preserves real filter and pthread mutex only for unhandled names; recognized services fail closed; no FS or savedata operations tested','Fast path omits the slow savedata mutex; domain requires stable mapped guest memory; concurrent mutation/unmap excluded','C body and savedata ASan/UBSan do not sanitize ARM64 assembly; inherited source-object provenance remains partial'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'compose-recipe.json').write_text(json.dumps(r,indent=2)+'\n')
for name in required+['compose-recipe.json','savedata-contract-recipe.json']:shutil.copy2(O/name,H/name)
print('READY_DIAGNOSTIC_COMPOSITION',r['substitution'][0]['after']['sha256'],'EVIDENCE',len(required))
