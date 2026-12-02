from pathlib import Path
import hashlib,json,datetime,shutil
O=Path(__file__).resolve().parent;R=O.parents[2]
def read(n):return json.loads((O/n).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
f=read('functional.json');a=read('instruction-audit.json');r=read('range-tests.json');c=read('compilation.json')
assert f['paired_cases']==184896 and f['interior_cases']==5376 and f['guard_cases']==4032
assert f['fault_invocations']==91392 and f['oracle_checks']==481968 and f['predicate_wrap_cases']==8640
assert a['trace_cases']==4608 and len(a['trace_mutants'])==5 and len(a['fault_PC_witnesses'])==9
assert len(r['results'])==5 and [x['delta'] for x in r['results'] if x['accepted']]==[-32768,32764]
mis=next(x for x in r['results'] if x['delta']==2);assert mis['linker_accepted'] and not mis['independent_checker_accepted'] and not mis['executed']
assert sha(O/'bank-aarch64-linux.elf')==c['elf_sha256']
for n,h in c['inputs'].items():assert sha(O/n)==h
refs=[O.parent/'tso-fallthrough-model.json',O.parent/'tso-diamond-contract.json',O.parent/'tso-diamond-contract/emitter-reference.txt',O.parent/'arm64-dead-nzcv-bank/bank.py',O.parent/'packed-cache-asm/state.S']
mutants=[{'mutation':'fence replaced by NOP','functional_mismatches':f['mutant_mismatches'][3],'detected_by':'actual linked instruction primitive trace','witness':a['trace_mutants']['lost_fence']},
 {'mutation':'wrong condition polarity','functional_mismatches':f['mutant_mismatches'][4],'detected_by':'functional and linked primitive trace'},
 {'mutation':'missing signed extension','functional_mismatches':f['mutant_mismatches'][5],'detected_by':'functional signed values and linked operation trace'},
 {'mutation':'missing slow route','functional_mismatches':f['mutant_mismatches'][6],'detected_by':'register/fault and linked primitive trace'},
 {'mutation':'island jumps directly to join','functional_mismatches':f['mutant_mismatches'][7],'detected_by':'functional and linked primitive trace'},
 {'mutation':'interior host entry remapped to slow memory instruction','functional_mismatches':f['mutant_mismatches'][0],'detected_by':'functional/scratch/fault'},
 {'mutation':'TSTBR14 outside signed range','detected_by':'real linker rejects -32772 and32768','evidence':'range-tests.json'},
 {'mutation':'TSTBR14 absolute unaligned destination','detected_by':'final instruction decode rejects target mismatch, despite linker exit0','witness':mis}]
j={'task':'T1881','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PASS_ISOLATED_AARCH64_BANK_BOUNDED','global_pass':False,
 'scope':'Linux/AArch64 synthetic bank only; no corpus/runtime/driver/clock changes, Switch objects, NRO, FTP or FPS claims. 64910 PF/AF barriers untouched because no corpus edited; x4/x5 ABI canaries separately checked.',
 'references':{str(p.relative_to(R)):sha(p) for p in refs},
 'source_identity':{'compiled_source_commit':c['source_commit'],'source_blob_matches':True,'compiled_sources_unchanged_after':True,'compilation_receipt':'compilation.json','precompile_push_receipt':'prepublication.json','generated_instruction_manifest':'generation.json'},
 'coverage':{'shapes':read('generation.json')['forms'],'data_registers':[14,16,17,20],'rows':36,'functions':288,'original_effective_sample_groups_bitwise_verified':a['frozen_samples'],
 'addresses':'All low5 residues0..31; arena alignment residues0..15, guest low addresses and near2^64 addresses with wrapping predicate ADD; host addition adjusted modulo2^64 to mapped arena. No wrapped pointer dereferenced outside mapping without guard.',
 'values':'zero, all ones, repeated sign bits, signbit-1 patterns, mixed data; store x16 uses guest address value; load x16 alias checked',
 'NZCV':'All16 values explicitly for every row and every remapped instruction entry; covering patterns throughout residues/guards',
 'functional_paired_cases':f['paired_cases'],'functional_invocations_per_pair':3,'interior_mapped_cases':f['interior_cases'],'guard_cases':f['guard_cases'],'last_valid_access_before_guard_checked':True,'independent_all_form_memory_width_decode':a['independent_all_form_memory_width_decode'],'total_real_fault_invocations_including_mutants':f['fault_invocations'],'independent_oracle_checks':f['oracle_checks'],'predicate_wrap_cases':f['predicate_wrap_cases'],'actual_instruction_trace_cases':a['trace_cases']},
 'functional_gate':{'status':'PASS_QEMU_FUNCTIONAL_ONLY','result':'functional.json','captures':'x14,x16,x17,x20,x7,arena, full NZCV, SP before/after, x4/x5/x15 canaries;192 memory bytes include data and both accessible guard edges. Compared original/new/island; successful normal-entry calls also checked by independent C data/memory/scratch oracle.',
 'ABI_limit':'Adapter follows prior banks save/restore scheme for AAPCS callee-saved GPRs. No full vector-register/scheduler/guest-context restoration claim; access snippets do not touch SIMD.',
 'faults':'Real Linux SIGSEGV and SIGBUS caught with SA_SIGINFO/ucontext, PC must be a registered actual memory instruction; compare register/NZCV/SP state, signal, fault address, operation ID and memory after partial stores. Nine representative PC witnesses across all3 layouts, all fault invocations validated; guard bank covers all36 rows.'},
 'primitive_trace_gate':{'status':'PASS_BOUNDED_LINKED_CFG_TRACE','evidence':'instruction-audit.json','method':'Independent raw-opcode CFG walks over linked ELF with per-residue predicate, memory/fence/sign-extension word traces; exact original/new/island trace comparison and primitive-word preservation. Not dynamic instruction event logging.',
 'fences':'All original DMB ISHLD after plain load and DMB ISH before plain store retained on slow paths. Fast LDAPR/H and STLR/H with exact widths/data fields retained; original sign extension preserved.',
 'fast_layout':'No B on successful fast CFG path; join directly follows last fast instruction; slow code/islands are after existing RET terminators in this isolated layout.'},
 'relocation_gate':{'status':'PASS_BOUNDED_FINAL_TARGET_CHECK','evidence':'range-tests.json','candidate_edges':a['edges'],'actual_TSTBR14_relocations':a['TSTBR14_relocations'],'actual_JUMP26_relocations':a['JUMP26_relocations'],'range_endpoints':'Real cross-object TSTBR14 links and taken execution at -32768 and32764 bytes. Linker rejects -32772 and32768; independent checker rejects unaligned +2, which linker silently truncates.',
 'island_limit':'Isolated layout has room for36 islands with real relocations and verified target/return displacement; no claim that real corpus gaps/capacity or all entries are certified.'},
 'memory_order_gate':{'status':'NOT_PROVEN_PHYSICAL_WEAK_ORDER','reason':'QEMU functional execution, actual fences and static primitive traces do not prove physical ARM weak ordering, atomicity/tearing or whole-game behavior. No physical target litmus performed.'},
 'mutants':mutants,
 'artifact':{'path':'out/night-20261201/tso-fallthrough-bank/bank-aarch64-linux.elf','sha256':c['elf_sha256'],'tracked_in_git':False},
 'reproduce':['Use source tree from compiled_source_commit; generate.py is deterministic and inputs must match compile receipts.','python3 out/night-20261201/tso-fallthrough-bank/run.py','python3 out/night-20261201/tso-fallthrough-bank/audit.py','python3 out/night-20261201/tso-fallthrough-bank/finalize.py'],
 'future_gate':['Before any corpus rewrite, certify all real incoming direct/indirect/resume/exception entries and original-PC remapping. Unknown entry => leave original diamond.', 'Validate every final branch displacement and decoded target identity after all linker layout changes; do not rely on linker exit0 or assume alignment.', 'Reserve unreachable-by-fallthrough island capacity, preserve metadata/unwind/fault maps, instruction semantics and x7 state. No scratch-clobbering veneer.', 'Hardware-supported ordering/atomicity/fault litmus plus physical profiling required for target correctness/performance claims.'],
 'free_bytes_at_finalize':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},
 'fixture_correction':'Earlier source commit2c29903ceee691ece2fb6d7ed4f031d9d7ef5303 used LDAPR X for signed4B load; superseded. Current compiled source uses LDAPR W + SXTW and independently decodes every memory width; last-valid guard accesses must succeed. Earlier counts/ELF receipts are not the current result.',
 'decision':'Isolated bank passes its bounded functional/trace/layout gates. Production eligibility and physical weak ordering remain unproved; no corpus patch authorized by this result.'}
(O/'verification.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps({'status':j['status'],'global_pass':j['global_pass'],'cases':f['paired_cases'],'faults':f['fault_invocations'],'trace_cases':a['trace_cases'],'mutants':len(mutants),'elf':c['elf_sha256']}))
