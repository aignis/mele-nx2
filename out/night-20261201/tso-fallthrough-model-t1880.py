from pathlib import Path
import json, hashlib, datetime, collections, itertools
O=Path(__file__).resolve().parent
M=(1<<64)-1
source=O/'tso-diamond-contract.json'
contract=json.loads(source.read_text())
assert contract['counts']['requested_narrow_diamonds']==1474760
# Instruction-level abstract machines. No hardware memory-model or ISA execution.
shapes=[('load',2,False,32),('load',2,True,32),('load',2,True,64),('load',4,False,32),('load',4,True,64),('load',8,False,64),('store',2,False,32),('store',4,False,32),('store',8,False,64)]
def blocks(shape,new=False,mut=None):
 d,n,s,b=shape
 slow=([('plain',)] + [('dmb','ishld')] if d=='load' else [('dmb','ish'),('plain',)])
 fast=[('host',),('ordered',)]+([('sign',)] if s else [])
 if mut=='lost_fence': slow=[x for x in slow if x[0]!='dmb']
 if mut=='lost_sign': fast=[x for x in fast if x[0]!='sign']
 if mut=='scratch': slow=[('host',)]+slow
 if mut=='nzcv': fast=[('flags',)]+fast
 if not new:
  return {'P':[('add',),('eor',),('tbz','F','S')], 'S':slow+[('b','J')], 'F':fast+[('fall','J')], 'J':[]}
 pred='tbz' if mut=='wrong_polarity' else 'tbnz'
 pre=[('add',),('eor',)]
 if mut=='host_guard': pre=[('host_add',),('host_eor',)]
 return {'P':pre+[(pred,'S','F')], 'F':fast+[('fall','S' if mut=='inline_swap' else 'J')], 'S':slow+[('b','F' if mut=='wrong_join' else 'J')], 'J':[]}
def run(cfg,shape,a,arena,val,nzcv=0,rd=14,fault=False,start='P',initial_scratch=0x1234,startpc=0):
 d,n,s,bits=shape
 regs={7:initial_scratch,16:a,28:arena,14:0xabcdef0123456789}
 # data alias with x16 deliberately tested; store source is then its address value.
 if rd!=16: regs[rd]=val if d=='store' else regs[14]
 trace=[]; ctl=[]; writes=[]; label=start; pc=startpc; steps=0
 def sx(v):
  if s and v&(1<<(8*n-1)): v-=1<<(8*n)
  return v&((1<<bits)-1)
 while label!='J':
  steps+=1
  if steps>32: return {'loop':True,'trace':trace}
  ins=cfg[label][pc]; pc+=1; op=ins[0]
  if op=='add': regs[7]=(regs[16]+n-1)&M
  elif op=='eor': regs[7]^=regs[16]
  elif op=='host_add': regs[7]=((regs[16]+regs[28])+n-1)&M
  elif op=='host_eor': regs[7]^=(regs[16]+regs[28])&M
  elif op=='host': regs[7]=(regs[28]+regs[16])&M
  elif op=='flags': nzcv^=4
  elif op in ('tbz','tbnz'):
   zero=(regs[7]&16)==0; taken=zero if op=='tbz' else not zero
   ctl.append((op,taken));label=ins[1] if taken else ins[2];pc=0
  elif op in ('b','fall'): ctl.append((op,True));label=ins[1];pc=0
  elif op=='dmb': trace.append(('DMB',ins[1]))
  elif op in ('plain','ordered'):
   addr=((regs[28]+regs[16])&M) if op=='plain' else regs[7]
   primitive=('LDR_signed' if s else 'LDR') if d=='load' and op=='plain' else ('LDAPR' if d=='load' else ('STR' if op=='plain' else 'STLR'))
   trace.append((primitive,n,addr,rd))
   if fault: return {'regs':regs,'nzcv':nzcv,'trace':trace,'writes':writes,'fault':True,'fault_op':primitive},ctl
   if d=='load': regs[rd]=sx(val&((1<<(8*n))-1)) if op=='plain' else val&((1<<(8*n))-1)
   else: writes=[((addr+i)&M,(regs[rd]>>(8*i))&255) for i in range(n)]
  elif op=='sign': regs[rd]=sx(regs[rd])
 return {'regs':regs,'nzcv':nzcv,'trace':trace,'writes':writes,'fault':False},ctl

def cases():
 # Every low5 residue, representative high bits, actual unsigned wrap, all base mod16.
 for shape,high,res,base_res,vi,rd,fault in itertools.product(shapes,[0,0x123456780000,M-31],range(32),range(16),range(5),[14,16],[False,True]):
  n=shape[1]; sign=1<<(n*8-1)
  val=[0,(1<<(n*8))-1,sign,sign-1,0xa55ac33cf00f8180&((1<<(n*8))-1)][vi]
  yield shape,(high+res)&M,0x100000+base_res,val,(res+vi)&15,rd,fault
count=0; by=collections.Counter(); digest=hashlib.sha256(); witnesses={}; examples={}; fast_ctl=collections.Counter(); slow_ctl=collections.Counter()
mutants=['lost_fence','lost_sign','scratch','nzcv','wrong_polarity','host_guard','inline_swap','wrong_join']
for shape,a,arena,val,nzcv,rd,fault in cases():
 old,cold=run(blocks(shape),shape,a,arena,val,nzcv,rd,fault)
 new,cnew=run(blocks(shape,True),shape,a,arena,val,nzcv,rd,fault)
 assert old==new,(shape,a,arena,old,new)
 icfg=blocks(shape,True); icfg['P'][-1]=('tbnz','I','F'); icfg['I']=[('b','S')]
 assert run(icfg,shape,a,arena,val,nzcv,rd,fault)[0]==old
 count+=1;by[str(shape)]+=1
 digest.update(json.dumps(new,sort_keys=True).encode())
 fast=(((a+shape[1]-1)&M)^a)&16==0
 # Only branch instructions, not fallthrough bookkeeping, count as executed branches.
 ctrl=[x for x in cnew if x[0]!='fall']
 if not fault: (fast_ctl if fast else slow_ctl)[str(ctrl)]+=1
 key=str((shape,fast,fault))
 if key not in examples: examples[key]={'shape':shape,'address':hex(a),'arena':hex(arena),'value':hex(val),'outcome':old,'old_control':cold,'new_control':cnew}
 for mut in mutants:
  if mut not in witnesses:
   altered=run(blocks(shape,True,mut),shape,a,arena,val,nzcv,rd,fault)
   observed=altered[0] if isinstance(altered,tuple) else altered
   if observed!=old: witnesses[mut]={'shape':shape,'address':hex(a),'arena':hex(arena),'value':hex(val),'nzcv':nzcv,'rd':rd,'fault_injected':fault,'reference':old,'mutant':observed}
assert set(witnesses)==set(mutants)
# Explicit NZCV sweep independent of the address/value covering schedule above.
flags_cases=0
for shape,res,nzcv in itertools.product(shapes,range(32),range(16)):
 assert run(blocks(shape),shape,res,0x100000,0x8000000000008000,nzcv)[0]==run(blocks(shape,True),shape,res,0x100000,0x8000000000008000,nzcv)[0]
 flags_cases+=1
# Branch immediate validation at final layout, including exact asymmetric upper bounds.
def fits(delta,bits): return delta%4==0 and -(1<<(bits+1))<=delta<=(1<<(bits+1))-4
def enc_tb(word,pc,target):
 delta=target-pc
 if not fits(delta,14): raise ValueError('TSTBR14 out of range or unaligned')
 return (word&~(0x3fff<<5))|(((delta//4)&0x3fff)<<5)
def dec_tb(word,pc):
 x=(word>>5)&0x3fff
 return pc+((x-(1<<14) if x&(1<<13) else x)*4)
range_tests=[]
for delta in [-32772,-32768,-4,0,4,32764,32768,2]:
 ok=fits(delta,14)
 if ok: assert dec_tb(enc_tb(0x37200007,0x10000,0x10000+delta),0x10000)==0x10000+delta
 else:
  try: enc_tb(0x37200007,0x10000,0x10000+delta); assert False
  except ValueError: pass
 range_tests.append({'delta':delta,'accepted':ok})
# A slow island can contain a B trampoline then remote S. Neither hop uses scratch.
island={'P':0x10000,'F':0x10004,'J':0x10010,'I':0x17000,'S':0x210000}
assert fits(island['I']-island['P'],14) and fits(island['S']-island['I'],26) and fits(island['J']-(island['S']+8),26)
# Deliberate interior entry counterexample: retaining old offset is not a remap.
interior_old=run(blocks(shapes[0]),shapes[0],0,0x100000,0xbeef,start='F')[0]
interior_wrong=run(blocks(shapes[0],True),shapes[0],0,0x100000,0xbeef,start='S')[0]
assert interior_old!=interior_wrong
interior_cases=0
for shape in shapes:
 oldcfg=blocks(shape);newcfg=blocks(shape,True)
 for label,seq in oldcfg.items():
  for slot in range(len(seq)):
   for scratch,rd,fault in itertools.product([0,16,0xdead],[14,16],[False,True]):
    args=dict(nzcv=15,rd=rd,fault=fault,start=label,startpc=slot,initial_scratch=scratch)
    assert run(oldcfg,shape,15,0x100000,0x8000000000008001,**args)[0]==run(newcfg,shape,15,0x100000,0x8000000000008001,**args)[0]
    interior_cases+=1
report={
 'task':'T1880','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PASS_ISOLATED_TRACE_MODEL_ONLY','global_pass':False,
 'input':{'path':'out/night-20261201/tso-diamond-contract.json','sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'effective_ELF133_sha256':contract['inputs']['out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf']},
 'scope':'No corpus/runtime edits, compilation, link, NRO, FTP or physical performance inference. 64910 PF/AF barriers and all unrelated primitives unchanged by scope.',
 'cfg':{'reused':'T1879 control_work_options[0] and emitter-reference orderedAccess lines364-372',
 'original':['P: ADD x7,x16,#N-1; EOR x7,x7,x16; TBZ w7,#4,F','S: original fenced access; B J','F: ADD x7,x28,x16; original ordered access; optional sign extension','J: original continuation'],
 'candidate':['P: same ADD/EOR; TBNZ w7,#4,S','F: same host ADD and ordered access/extension','J: original continuation, immediately after F','S: out of line, same fenced access; B J'],
 'placement':'S is after an existing non-fallthrough terminator, or in a dedicated cold section. Never append S directly at J or insert it into an otherwise live fallthrough. Keep J adjacent to F. B J is on slow path only; no new unconditional branch on fast path.',
 'instruction_effect':'Fast: TBZ taken becomes TBNZ not taken, remaining instructions same. Slow: TBZ not taken + B J becomes TBNZ taken + B J. Island adds only slow B hops. Static layout and cache effects unknown.',
 'fast_branch_histogram':dict(fast_ctl),'slow_branch_histogram':dict(slow_ctl)},
 'semantics':{'shapes':shapes,'slow_load':'Exact original signed/unsigned LDR of N bytes, DMB ISHLD afterwards','slow_store':'DMB ISH before exact STR of N bytes','fast':'ADD host; exact LDAPR/H or STLR/H with original data register and width, original SXTH W/X or SXTW X as required',
 'nzcv':'ADD and EOR non-S, TBZ/TBNZ and B preserve NZCV. All 16 NZCV combinations explicitly swept.',
 'scratch':'x7 remains host pointer on fast path, ADD/EOR result on slow path, including memory-fault prefix. Do not normalize scratch at join; loads overwriting x16 tested. No scratch veneers/calls permitted.',
 'condition':'Same guest VA bit4 test recomputed every access. No cached guard, no specialization, no privacy claim.',
 'alignment':'All 16 arena base residues covered: aligned0 and misaligned1..15. Equality holds even where inherited predicate is unsafe for host crossing. Model equivalence does not repair/prove inherited alignment contract.',
 'faults':'Abstract injected memory fault compares prior trace and registers; future bank must preserve exact host-PC mapping and exception/resume metadata. Symbolic fault is not an ARM fault proof.'},
 'model':{'equivalence_cases':count,'nzcv_extra_cases':flags_cases,'island_equivalence_cases':count,'mapped_instruction_interior_cases':interior_cases,'by_shape':dict(by),'trace_result_sha256':digest.hexdigest(),'residues':'all0..31 (both bit4 phases), hence all mod16; high0,0x123456780000,2^64-32 including ADD wrap; arena residues0..15','values':'zero, all ones, sign bit, signbit-1, mixed bits; rd14 and rd16; success and fault','trace_comparison':'Exact primitive identity,width,address,data register,fence order; result registers including x7/x16/x28, NZCV, written bytes and fault prefix. Memory reads are supplied observations, not concurrent-memory simulation.'},
 'layout_contract':{'TSTBR14':'byte delta target-PC must be divisible by4 and in [-32768,32764]. Decode final instruction and compare intended label after all relaxation/alignment. Never truncate.',
 'JUMP26':'B byte delta in [-134217728,134217724], divisible by4. No BL, x16/x17 veneers, ADRP or literal loads replacing it without separate proof.',
 'island_rule':['First try direct S within TSTBR14 range at an unreachable-by-fallthrough gap.','Otherwise place unique per-site I: B S in such a gap within range of P; S keeps exact primitives and B J.','Every hop and return must satisfy JUMP26. If no single-hop B works, only preallocated no-fallthrough B-chain nodes with each hop verified; otherwise leave original diamond unchanged.','Reserve gaps before emission; recompute final addresses to fixed point including all pool/alignment growth; revalidate every edge, no islands on any fast fallthrough. Do not assume one island per32KiB is sufficient: verify each actual site.','If capacity, entry mapping, fault/unwind ranges or range proof fails, retain original site. No forced inline skip branch.'],
 'example':island,'boundary_tests':range_tests,
 'relocations':'Move at generator/CFG level with unique labels per site. Rebind local labels and R_AARCH64_TSTBR14/JUMP26 if emitted; assembler-resolved edges also decoded. Recalculate all moved PC-relative ADR/ADRP/LD literal/branch references and incoming references, symbol sizes and unwind/exception/fault/debug ranges. Raw TBZ bit24 xor alone leaves the wrong target; not a binary patch recipe.'},
 'entries':{'rule':'Default eligibility requires no unknown incoming edge to moved interiors. Enumerate direct relocations, function/address-taken targets, indirect dispatch tables, exception and scheduler resume PCs. Unknown indirect/resume entry => retain original. For approved interior entries map every original instruction boundary to the identical operation with its incoming register state, including slow B join and sign-extension entry, without rerunning the predicate or an earlier access.',
 'counterexample':{'old_F_entry':interior_old,'wrong_old_offset_entry':interior_wrong},'proof_status':'Abstract per-operation entry map checked for every instruction slot with arbitrary scratch0/16/0xdead, rd14/16 and faults; this assumes retargeting. No real-site entry certificate; none of1474760 sites approved for rewriting.'},
 'mutants':witnesses,
 'future_bank_gate':['Independent ISA decode for all six widths/directions plus signed half W/X and signed word X; exact input/output liveness and every entry mapped or rejected.', 'Generate and independently validate final full CFG/relocations, direct and indirect/resume entries, ranges, island fallthrough exclusion, fault-PC mapping, unwind ranges and unchanged unrelated barriers.', 'Run paired emitted-code bank with actual bytes and scratch/NZCV captures: exhaustive residues, both arena alignment classes, wrap traps, data-register aliases, random values, injected faults, callbacks/reentry/resume states. No guest-wrap host dereference without a safe arena/trap harness.', 'Reject mutants here plus missing return, wrong TSTBR14 displacement, accidental fallthrough into an island and incomplete interior entry maps.', 'Shared-memory ordering/atomicity/fault litmus on target ISA and supported features; symbolic identical traces do not constitute an ARM memory proof.', 'Only then consider isolated implementation; physical branch frequency and measurements required for any speed claim.'],
 'decision':'Retain design for a future isolated emitted-code bank; production transformation blocked by actual-site CFG/entry/relocation/fault mapping evidence. No global PASS or claimed gain.'}
(O/'tso-fallthrough-model.json').write_text(json.dumps(report,indent=2)+'\n')
(O/'tso-fallthrough-model-examples-t1880.json').write_text(json.dumps(examples,indent=2)+'\n')
print(json.dumps({'status':report['status'],'cases':count,'nzcv':flags_cases,'mutants_killed':list(witnesses),'digest':digest.hexdigest()}))
