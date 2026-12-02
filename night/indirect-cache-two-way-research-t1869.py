from pathlib import Path
import subprocess,json,hashlib,itertools,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';repo='/home/icasula/e1-spin-fastpath/src'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
local=subprocess.run(['git','-C',repo,'grep','-n','-i','-e','two-way','-e','set-associative','-e','victim cache','HEAD','--','runtime','tests','tools','third_party'],capture_output=True,text=True)
assert local.returncode in (0,1),local.stderr
# Abstract model only: all actions are indivisible64; no simulation of ARM ordering.
M={32:0x1000,4129:0x2000,2080:0x3000}
def h(k):return k^(k>>12)
assert h(32)%4096==h(4129)%4096 and h(2080)%4096!=h(32)%4096
assert len({h(k)%2048 for k in M})==1
def packed(k):return M[k]<<32|k
def accept(p,k):return p>>32!=0 and (p&0xffffffff)==k
# Reordered publication included: independent slot stores need not be observed as a pair.
checks=0
for init in [(0,0),(packed(32),packed(4129)),(packed(2080),packed(32))]:
 for order in itertools.permutations(('AR','AS','AP','BR','BS','BP')):
  if order.index('AR')>min(order.index('AS'),order.index('AP')) or order.index('BR')>min(order.index('BS'),order.index('BP')):continue
  state=list(init);old={}
  for ev in order:
   w,op=ev;new=packed(32 if w=='A' else 4129)
   if op=='R':old[w]=state[0]
   elif op=='S':state[1]=old[w] if old[w]!=new else state[1]
   else:state[0]=new
   for p in state:
    for key in list(M)+[0,32+(1<<32)]:
     if accept(p,key):assert p>>32==M[key]
     checks+=1
# Independent primary/secondary observations can be arbitrarily stale; each accepted word remains valid.
words=[0]+[packed(k) for k in M]
for p,s,k in itertools.product(words,words,list(M)+[0,32+(1<<32)]):
 got=next((v>>32 for v in (p,s) if accept(v,k)),None)
 assert got is None or got==M[k];checks+=1
# Structural negative tests: mixed halves and truncated key comparison must be rejected.
a,b=list(M)[:2];mixed=(M[b]<<32)|a
assert accept(mixed,a) and mixed>>32!=M[a]
assert (packed(a)&0xffffffff)==((a+(1<<32))&0xffffffff) and not accept(packed(a),a+(1<<32))
def replay(seq,two):
 table={};hits=[0,0];miss=0
 for k in seq:
  i=h(k)&(2047 if two else 4095);slots=table.setdefault(i,[None,None] if two else [None])
  if k in slots:hits[slots.index(k)]+=1
  else:
   miss+=1
   if two:slots[1]=slots[0]
   slots[0]=k
 return {'primary_hits':hits[0],'secondary_hits':hits[1],'misses':miss}
synthetic={name:{'synthetic':True,'events':len(seq),'direct':replay(seq,False),'two_way':replay(seq,True)} for name,seq in [('same_direct_pair',[a,b]*16),('merged_three_keys',[a,b,2080]*16)]}
inputs=['packed-cache-asm/compose-recipe.json','indirect-hit-prologue/compose-recipe.json','indirect-hit-prologue/candidate.S','I07-hit-prologue/verification.json','I07-hit-prologue/packed-final-gates.json','indirect-packed-cache-recipe.json','physical-dispatch-config.json']
d={
 'task':'T1869','delivery':'out/night-20261201/indirect-cache-two-way-recipe.json','status':'BOUNDED_MODEL_COMPLETE_NOT_IMPLEMENTED','global_pass':False,
 'recommendation':'Viable correctness contract for a future isolated ASM pilot; do not replace I07 or claim performance benefit. Gain UNKNOWN without accredited ordered physical dispatch stream. Prefer measurement before implementation; no NRO requested.',
 'scope':'Research/model only. No runtime/corpus edits, compile, link, FTP or SD allocation. I06/I07 unchanged.',
 'inputs_sha256':{str(Path('out/night-20261201')/f):sha(O/f) for f in inputs},
 'parent_identity':{'elf_sha256':'731fe5ce2dd591ec9faf36dd6f1083ec0ccfaa51d4e4d70a95bdc79fb271458c','object_sha256':'e4d336e7904bacd30ef1f50a2e23b0d4ba2ec5cebd33c63ec265373653f22d5b','identity_scope':'Producer frozen hashes; no expensive ELF rehash needed for this non-binary model'},
 'precedents':[
 {'source':'https://chromium.googlesource.com/v8/v8/+/e6b3002a613da0aa63d039e9629a3688825d22d3/src/ic/stub-cache.h','finding':'Lines118-123 describe demoting displaced primary to secondary. Mature megamorphic handler cache; different hashes, sizes and GC lifetime. Policy precedent only, NOT concurrent packed64 proof. No source copied; V8 BSD license.'},
 {'source':'https://www.qemu.org/docs/master/devel/tcg.html','finding':'lookup_and_goto_ptr returns matching translated block or fallback. General dispatch/fallback precedent, not a two-way shared packed proof.'},
 {'source':'out/night-20261201/indirect-packed-cache-recipe.json','finding':'Existing local T1804 atomic64 immutable mapping contract, FEX/QEMU comparisons and ARM ABI reference inherited; this model adds no lifetime state.'}],
 'local_precedent_search':{'repository':repo,'commit':subprocess.check_output(['git','-C',repo,'rev-parse','HEAD']).decode().strip(),'scope':['runtime','tests','tools','third_party'],'terms':['two-way','set-associative','victim cache'],'hits':local.stdout.splitlines()[:30],'total_matching_lines':len(local.stdout.splitlines()),'limit':'Tracked HEAD only; no absence claim beyond these terms/paths'},
 'layout':{'bytes':32768,'sets':2048,'ways':2,'entry_bytes':8,'set_stride':16,'alignment':64,'index':'(full64_rip XOR (full64_rip >> 12)) & 2047','entry':'low32 exact guest key; high32 unsigned byte RVA from immutable runtime &_start; RVA0 invalid; key0 allowed','memory':'Aligned64 LDR/STR only in Normal coherent cacheable RW memory. Separate 64-bit slots, NOT atomic128 or LDP pair snapshot. Same BSS symbol/size; retain old unused legacy BSS as I07. No additional policy bits/TLS/epoch.'},
 'reader':{'algorithm':'Keep x1 as set address: EOR x16,x0,x0 LSR12; AND2047; ADRP+ADD base; ADD x1,x1,x16 LSL4. LDR X2 slot0; MOV W16,W2; EOR X16,X16,X0; CBNZ secondary; LSR X16,X2,32; CBZ secondary. Existing ADRP+ADD base and ADD target then exact I07 quota/hit exit. Secondary is out of line after hit BR: LDR X2,[X1,8], same full64 comparison and nonzero RVA; failure existing miss; success B shared target decode. No hit promotion or stores.',
 'preserved':'I07 x1/x2 16-byte spill only; x3/x17 untouched; x0 full64 unchanged; no NZCV-setting operations; x16 only result/scratch; quotas/gates/diagnostic sampling/CALL/JMP and fallback unchanged. Empty primary key0 must still probe secondary, not terminate early.'},
 'replacement':{'policy':'On representable slow lookup result form new immutable packed64 as I07. Set address uses mask2047/stride16. LDR X7 primary once; EOR temp,X7,new and CBZ skip if identical; STR X7 to secondary; STR new to primary. No retry/lock/CAS. Duplicate-suppression avoids evicting useful secondary on quota/gate-induced slow lookup of existing primary. No swap/promotion on hit.',
 'linearization':'Each slot publication has its own atomic store; there is deliberately NO set-level linearization, FIFO/LRU or capacity guarantee under concurrency. Sequential miss fills keep the last two different inserted keys, not two most recently used keys.',
 'race':'Writers may read stale primary, overwrite each other, duplicate entries or lose a newly cached key. Stores may be observed in either order. Readers may combine observations from different times. Every accepted single word still belongs to immutable mapping M; cache loss only invokes original resolver. Secondary observed before primary does not require DMB/LDAR/STLR for correctness.',
 'lifetime':'All rows/base/code already published by original loader/thread-start protocol and immutable for entire guest execution. Payload only selects existing code, publishes no new code/data. Reject any runtime rebinding/unload/reset or mixed-size/debug/C access. Atomic64 alone does not solve reclamation; no new lifetime protocol authorized.'},
 'proof':{'invariant':'Every nonzero slot is zero-initialized invalid or a complete P(k,M(k)) previously produced by certified resolver; copied primary preserves invariant. Reader accepts only full64 key equality and nonzero RVA from SAME loaded word; then target=base+M(k). Induction independent of slot ordering, duplicate entries and ABA. Progress of guest does not require successful insertion or waiting.',
 'assumptions':'Inherited I07 mapping/initial publication and unchanged resolver contracts; atomicity of naturally aligned64 LDR/STR on effective Normal coherent mapping; deterministic map for key. No C11 atomics claim for ASM payload. Existing final gates inherited as contracts, not newly physically demonstrated.'},
 'cost_model':{'units':'Dynamic AArch64 instruction counts from first hash EOR through target ADD, excluding identical gates/spill/quota/exit; proposed sequence, not compiled or cycle measured.',
 'direct_primary_hit':13,'two_way_primary_hit':14,'two_way_secondary_hit_after_primary_key_mismatch':19,
 'direct_key_mismatch_to_miss':8,'two_way_both_key_mismatch_to_miss':13,
 'two_way_primary_invalid_RVA_then_secondary_hit':21,'two_way_both_equal_key_but_invalid_RVA_to_miss':17,
 'fill_direct_representable':19,'fill_two_way_different_primary':23,'fill_scope':'From initial CBZ target through final STR; unchanged representability validation, plus LDR/EOR/CBZ/STR demotion; identical-primary path skips both stores.',
 'memory':'Primary hit: one atomic64 load as I07; secondary hit/miss: second atomic64 load dependent on first comparison. AoS set16 fits within64-byte line when base64 aligned; does not prove resident cacheline or load latency. Different fill: two stores versus one, plus primary load.',
 'alternatives':'SoA [2048 primary][2048 secondary] permits original indexed LDR on primary (no extra ADD) but secondary needs index recomputation after X16 clobber and separate base offset; no implementation selected. Deterministic key-selected way merely partitions back into direct mapping; no genuine collision adaptability. LRU/round-robin bits add state; multiword swaps/locks rejected.',
 'threshold':'No static aggregate speedup. Let pD,pP,pS and mD,m2 be measured distributions, and H_D,H_P,H_S,C_D,C_2 measured complete hit/miss costs (including fills): require pD*H_D+mD*C_D > pP*H_P+pS*H_S+m2*C_2. Miss cost and distributions unavailable. High-bit hash folding can merge two old buckets and regress even at equal bytes.'},
 'trace_evidence':{'physical_stream_used':False,'reason':'No provenance-accredited ordered dispatch access stream established in inspected inputs. T1812 physical-dispatch-config records no direct hit/miss counts. Existing QEMU ABI/stress cases are synthetic; profiler samples, histograms and static rows cannot be replayed as chronological target stream. No new corpus or broad scan performed.','required':'Exact build/source hashes, complete ordered target events with gaps/loss and thread identity, gate/quota states; multithread chronology must either preserve interleaving or bound alternatives.'},
 'bounded_model':{'kind':'Pure Python abstract events, not runtime or ARM execution','checks':checks,'result':'PASS_UNDER_STATED_ATOMIC_WORD_ASSUMPTIONS','writers':'Two concurrent writers, three initial states, all read-before-own-stores interleavings including independently reordered slot-store visibility; each event checked. Independent arbitrary stale slot samples also checked. No weak-memory/ISA proof or physical performance inference.','synthetic_replays':synthetic,'mutants_detected':['mixed32 key/RVA publication produces accepted wrong target','truncated64 key comparison falsely hits key+2^32']},
 'future_tests_required':[
 'OFF reproduces exact I07 allocated sections/symbols/relocations; STATS/nonpacked preserved; ON only bare_dispatch_guest.o, no TLS/state growth.',
 'Real CALL/JMP ABI/SP/LR/NZCV/GPR/SIMD banks for primary/secondary/miss, native/cooperative quota0/1/2, stable sampling/diag gates, callback reentry and high64 aliases.',
 'Resolver boundary cases key0, high-bit RIP, null target, RVA0/2^32/negative, unaligned/nonexecutable and host/external fallback; no speculative acceptance/truncation.',
 'Atomic64 litmus and concurrent writer/read stress with distinct halves, duplicate fills, delayed/reentrant writers, ABA and stale demotion. No assertion requiring two unique keys or simultaneous set snapshot.',
 'Mutants: split STR W payload; accept low32 only; use primary key with secondary RVA; skip second on empty primary key0; mismatched hash/stride; use CMP in fast path; hit promotion with separate half stores; relax initial loader publication; dynamic code rebind. Oracle must reject unsafe behavior/contracts.',
 'Final map/Normal coherent RW/alignment, row64 bounds/executable/RVA uniqueness, constructor/live-reset audit, complete ASM consumers, check_nro/ISA/startup and independent review before any later delivery.'
 ],
 'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'disk':{'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'vhdx_bytes':next(Path('/mnt/c/Users/halco/AppData/Local/Packages').glob('CanonicalGroupLimited.Ubuntu_*/LocalState/ext4.vhdx')).stat().st_size}
}
p=O/'indirect-cache-two-way-recipe.json';p.write_text(json.dumps(d,indent=2)+'\n')
print(json.dumps({'recipe':str(p),'checks':checks,'synthetic':synthetic,'local_hits':d['local_precedent_search']['total_matching_lines']}))
