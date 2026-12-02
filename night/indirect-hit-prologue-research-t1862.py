from pathlib import Path
import hashlib,json,datetime,subprocess,shutil,os
R=Path('/mnt/v/masseffect/me1-sw2'); O=R/'out/night-20261201'; E=O/'indirect-hit-prologue-evidence-t1862'; E.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
files=['packed-cache-asm/candidate.S','packed-cache-asm/ON.o','packed-cache-asm/ON.receipt.json','packed-cache-asm/build_bank.py','quota-native/candidate.c','quota-native/context.S','indirect-counter/cache-fixture.S','indirect-dispatch-recipe.json','I06-packed-cache/_recomp_indirect_call.dis','I06-packed-cache/_recomp_indirect_jump.dis','I06-packed-cache/verification.json','I06-packed-cache/isa.json','I06-packed-cache/I06-packed-cache-ME1-nx2.elf','arm64-dead-nzcv-bank/async-contract.json']
inputs=[dict(path='out/night-20261201/'+n,sha256=sha(O/n),bytes=(O/n).stat().st_size) for n in files]
elf=O/'I06-packed-cache/I06-packed-cache-ME1-nx2.elf'
cmd=['llvm-objdump-19','-d','--start-address=172556488','--stop-address=172556532',str(elf)]
(E/'guest-context.dis').write_bytes(subprocess.check_output(cmd))
old=Path('/home/icasula/e1-t793-indirect-fastpath/out/t793/abi-results.json')
(E/'historical-abi-results.json').write_bytes(old.read_bytes())
j={
 'task':'T1862','delivery':'out/night-20261201/indirect-hit-prologue-recipe.json','status':'RECIPE_RESEARCH_ONLY_NOT_IMPLEMENTED','activation_allowed':False,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'scope':'CACHE_FAST is the actual macro name (task called it CACHE_LOOKUP). Both CALL and JMP packed hit paths; no HLE resolver/index changes.',
 'inputs':inputs,
 'precedents':[
 {'path':'out/night-20261201/indirect-dispatch-recipe.json','finding':'T1755 ABI explicitly preserves x1,x2,x3,x17 on fast route; x16 scratch/result. Existing T793 slow-none/legacy/row and HLE reentry are precedents, not a proof of this new allocation.'},
 {'path':'tests/arm64/indirect/reference_bridge.S','finding':'608-byte slow bridge saves x8..x15, SIMD, LR and NZCV; AAPCS scratch status alone cannot license new clobbers on fast guest route.'},
 {'path':'out/night-20261201/quota-native/candidate.c','finding':'inspect asserts every x1..x29 except x16 equals entry seed, including all four saved registers. inspect_slow excludes x1..x7 and x17; do not extend this test omission to a global dead-register claim.'},
 {'path':'out/night-20261201/packed-cache-asm/build_bank.py','finding':'Existing production fixture covers full state, routes, native/cooperative quota, nested callbacks and software flags. Reuse fixtures in future; none rerun here.'}],
 'consumers':[
 {'kind':'CALL fast','pc':'0xa4965bc..0xa49665c','boundary':'BR x16 tail transfer with entry LR; target capture consumes x1,x2,x3,x17; all four entry values required by inherited fast contract.'},
 {'kind':'JMP fast','pc':'0xa496808..0xa4968a8','boundary':'Same obligations; incoming LR and SP unchanged at target.'},
 {'kind':'all rejects','pc':'CALL 0xa496660; JMP 0xa4968ac','boundary':'diag veto, sampler veto, packed key mismatch, zero offset, quota=0 or1 converge on restoration then SAVE. Preserve x1/x2/x3/x17 at this cut, rather than assuming anything dead.'},
 {'kind':'slow entry x16','pc':'CALL SAVE 0xa496668..0xa4966cc -> context 0xa4900c8..0xa4900f0','boundary':'SAVE stores x0, flags, x8..x15, vectors and x29/x30 without reading x16. Guest context helper starts MRS x16 and overwrites it before use; no dependency on incoming x16 on synchronous rejects.'},
 {'kind':'slow resolved call/jump, external fallback, host bridge','boundary':'All downstream code remains byte-equivalent at source level, with same state entering SAVE except scratch x16. Existing RESTORE_LIVE and RELEASE retain NZCV, guest target, LR and stack behavior. Native guest target, external NULL and host NULL retain separate routes.'}],
 'register_matrix':{
 'x1':{'hit_call_jump':'must preserve entry value','every_reject':'restore before SAVE','plan':'save/restore with x2; guards/base/TLS/quota address'},
 'x2':{'hit_call_jump':'must preserve entry value','every_reject':'restore before SAVE conservatively; SAVE immediately overwrites x2 with NZCV','plan':'save/restore with x1; guard values/packed64/TLS values'},
 'x3':{'hit_call_jump':'must preserve entry value','every_reject':'preserve at cut; later slow code may use as scratch','plan':'never touch in optimized macro; no spill required'},
 'x17':{'hit_call_jump':'must preserve entry value','every_reject':'preserve at cut; later slow threshold uses x17','plan':'never touch in optimized macro; no spill required'},
 'x16':{'hit_call_jump':'target result required, not incoming value','every_reject':'existing helper overwrites before synchronous consumer','plan':'reuse across nonoverlapping index, key-compare, target lifetimes; do not borrow other registers'}},
 'recipe':{
 'admission':'LIFT_INDIRECT_PACKED_CACHE && !LIFT_INDIRECT_STATS and existing fast-path diagnostic/trace compile gates. Existing original code retained for nonpacked and STATS configurations; no guard removed.',
 'allocation_steps':[
 'One STP x1,x2 preindexed -16 replaces two STP and32-byte frame. Leave x3,x17 untouched throughout macro.',
 'Keep both LDAR diagnostic/sampler gates in same order and with same acquire semantics using x1/x2.',
 'Compute existing EOR/AND hash into x16; x1 holds packed-cache base. Use indexed LDR x2,[x1,x16,LSL #3] instead of separate ADD bucket pointer plus LDR.',
 'MOV w16,w2 zero-extends key; EOR x16,x16,x0 and CBNZ mismatch. Must compare full64 x0, never EOR w16,w16,w0: high guest bits must reject.',
 'LSR x16,x2,#32 then original zero-offset rejection and _start base addition. x16 now holds final target.',
 'Retain exact native preemptive/TLS/quota sequence x1/x2. Quota0 and1 reject without storing; cooperative >1 decrements once; native bypass does not decrement.',
 'At hit and every reject use one LDP x1,x2 postindexed16. Hit BR x16; reject enters unchanged SAVE.',
 'Keep STATS original: STXR status currently needs w3; no status/data/base overlap tricks. Keep nonpacked seqlock implementation and ordering unchanged.'],
 'unchanged':['x0 guest target','x4/x5 PF/AF','all guest mapped GPRs/SIMD','NZCV at every instruction (only non-S operations)','FPCR/FPSR','LR and tail transfer','quota/TLS layout','all diagnostic gates and slow diagnostic calls','CACHE_STORE and publication/lifetime contract','callback/reentry and fallback behavior'],
 'static_delta_only':{'fast_hit':'two memory instructions removed (one STP and one LDP), plus one address ADD via indexed LDR; 32 ->16 bytes frame. Three fewer executed instructions on packed hit, conditional on eventual emitted code.', 'reject':'early diag/sampler rejects two fewer instructions; rejects after cache load three fewer. Not a cycle, frequency or FPS estimate.'}},
 'limits':['No implementation, assembler, QEMU, NRO, FTP or runtime/corpus edits performed.', 'Synchronous boundary reasoning does not establish exact asynchronous crash-snapshot equivalence: transient x16, SP, scratch contents and saved-stack addresses differ. T1861 identified libnx crash context observer; preserve NZCV exactly here but diagnostic supported-domain/PC mapping review remains required.', 'Not a general ABI deadness proof. All four original values retained at fast target and reject cut; no evidence licenses dropping their values.', 'Nonpacked/STATS remain original; no all-configuration prologue reduction claimed.'],
 'necessary_future_tests':[
 'Produce fresh exact OFF object with source/blob/build receipt; match I06 selected object allocated sections, symbols and relocations before ON.',
 'Inspect emitted CALL/JMP all exits; prove x3/x17 never written within optimized macro; only x1/x2 spills, balanced16-byte stack, x16 target, no S-form/NZCV access or guard omission. Check high32 mismatch, full64 guest target and zero offset.',
 'Extend existing production ABI bank with arbitrary four-register seeds/all16 NZCV, GPR/SIMD/PF/AF/FPCR/FPSR/LR/SP and canaries; compare target capture AND pre-SAVE reject boundary, not just slow final subset.',
 'Exercise both call/jump; native/cooperative quota0,1,2,UINT_MAX; both veto gates, mismatch/collision/high32 target, zero target; slow resolved, external NULL and host bridge; nested callbacks/cooperative switches/thread principal-worker and repeated reentry.',
 'Compile matrix packed OFF/ON, STATS OFF/ON, trace/diagnostic exclusion and Switch/Linux TLS. Original fallback variants must remain equivalent; STATS exact count/exclusive loop retained.',
 'Mutation checks: lost x3/x17, wrong frame offset, quota off-by-one, missing gate, flags compare, low32-only compare, LR loss and double fallback must fail.',
 'Review async crash diagnostics for changed scratch/SP windows explicitly; no waiver inferred. Then normal final link/check_nro/ISA/startup/consumer verification in separately authorized composition; retain inherited I06 lifetime gates.'],
 'publication':'separate isolated-index commit; no integration/me1 ref or checkout modification'
}
(O/'indirect-hit-prologue-recipe.json').write_text(json.dumps(j,indent=2)+'\n')
print(j['status'],len(inputs),'hashed inputs; recipe written')
