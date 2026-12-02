from pathlib import Path
import subprocess,json,re,hashlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hit-prologue';P=R/'out/night-20261201/packed-cache-asm';T=Path('/tmp/me1-build/t1865');A=R/'out/night-20261201/arm64-dead-nzcv-bank/async-evidence'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def put(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
# Parse actual Switch ON instructions; traverse all conditional outcomes to fast exits.
dis=(O/'ON-disassembly.txt').read_text();inst={};symbols={}
for line in dis.splitlines():
 m=re.match(r'^([0-9a-f]+) <([^>]+)>:',line)
 if m:symbols[m[2]]=int(m[1],16)
 m=re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\S+)\s*(.*)',line)
 if m:inst[int(m[1],16)]=(m[2],m[3])
proof=[]
for sym in ['_recomp_indirect_call','_recomp_indirect_jump']:
 root=symbols[sym];pending=[(root,0)];seen=set();ends=[];states=[]
 while pending:
  pc,sp=pending.pop()
  if (pc,sp) in seen:continue
  seen.add((pc,sp));op,args=inst[pc];states.append({'offset':hex(pc-root),'instruction':op+' '+args,'sp_delta_before':sp})
  if op=='sub' and args.startswith('sp, sp, #0x260'):
   assert sp==0;ends.append({'kind':'reject_to_SAVE','offset':hex(pc-root),'sp_delta':sp});continue
  if op=='br':
   assert args=='x16' and sp==0;ends.append({'kind':'hit','offset':hex(pc-root),'sp_delta':sp});continue
  assert op in ['stp','ldp','adrp','add','ldar','cbnz','eor','and','ldr','mov','lsr','cbz','mrs','sub','str'],(pc,op,args)
  assert not args.startswith('x3,') and not args.startswith('x17,')
  if op=='mrs':assert args=='x1, tpidrro_el0'
  if op=='stp':assert args=='x1, x2, [sp, #-16]!' and sp==0;sp=-16
  if op=='ldp':assert args=='x1, x2, [sp], #16' and sp==-16;sp=0
  assert sp in [-16,0] and sp%16==0
  if op in ['cbz','cbnz']:
   dest=int(re.search(r', ([0-9a-f]+) <',args)[1],16);pending.append((dest,sp))
  pending.append((pc+4,sp))
 assert len(ends)==2
 proof.append({'symbol':sym,'root':hex(root),'reachable_states':states,'exits':ends,'all_paths_balanced':True,'all_intermediate_SP_aligned':True,'no_NZCV_writes':True,'x3_x17_untouched':True})
put(O/'stack-cfg.json',{'status':'PASS_ALL_EMITTED_FAST_CFG_EDGES','functions':proof})
s=(O/'candidate.S').read_text();p=(P/'candidate.S').read_text();assert s[s.index('    .macro CACHE_STORE'):]==p[p.index('    .macro CACHE_STORE'):]
# Bind current I06 observers; use its symbols/bytes, not I02 addresses from historical analysis.
elf=R/'out/night-20261201/I06-packed-cache/I06-packed-cache-ME1-nx2.elf'
names=['__libnx_exception_entry','__libnx_exception_entry_start','__libnx_exception_returnentry','__libnx_exception_handler','ctx_switch','_recomp_guest_context_v2','_shim_signal','_shim_sigaction']
cmd=['llvm-objdump-19','-d','--disassemble-symbols='+','.join(names),str(elf)]
(O/'async-I06.dis').write_bytes(subprocess.check_output(cmd))
assert '__libnx_exception_handler' in (O/'async-I06.dis').read_text()
asyncj={'task':'T1865','status':'FUNCTIONAL_RESUME_AND_VALID_RAW_DIAGNOSTICS_UNDER_INHERITED_OS_CONTEXT_CONTRACT','contract':'User T1865 permits different transient scratch/SP snapshots between instructions; preserve functional resume and valid version-specific diagnostics, not byte-identical internal dumps. No runtime diagnostic changes.',
 'evidence':{str(x.relative_to(R)):sha(x) for x in [O/'async-I06.dis',O/'stack-cfg.json',A/'crash_report.c',A/'arm-thread_context.h',R/'out/night-20261201/arm64-dead-nzcv-bank/async-contract.json']},
 'capture_resume':[
 'At every emitted fast instruction boundary SP is S or S-16,16-aligned. Live entry x1/x2 reside at [S-16,S-8] while scratch x1/x2 are used; x3/x17 and LR remain live untouched. LDP restores x1/x2 with SP=S before either exit.',
 'An ordinary preemption/capture that saves and restores complete host context including PC, SP, NZCV, GPR/SIMD and TLS resumes the interrupted version at its own PC with its own stack; no register is reconstructed using parent-frame offsets. This is inherited trusted OS behavior, not newly proved Horizon scheduler behavior.',
 'No function/callback/scheduler call exists inside emitted fast window. Quota exhaustion restores frame then uses unchanged slow path where cooperative context switching/callbacks occur; real banks cover those boundaries.',
 'NZCV/FPCR/FPSR/SIMD/PF/AF are never modified by optimized fast instructions; no transient flag divergence such as T1861 RMIF arises. Current macro state passes full boundary bank.'
 ],
 'terminal_diagnostics':[
 'Effective I06 libnx exception entry copies supplied registers, SP, PC, SIMD and PSTATE into ThreadExceptionDump and switches return to exception handler stack. Handler reports raw captured host state and exits; it does not resume normal guest via an unwinder.',
 'Frozen crash_report.c explicitly reports raw sp/fp and all29 GPRs; stack_scan=skipped, no faulting-stack walk. Current I06 disassembly corroborates SP dump offset0x108, FP0xf8, PC0x110, PSTATE0x320 and GPR loop. Thus smaller spill area does not invalidate a fixed32-byte unwinding assumption in this handler.',
 'Transient x16 now holds hash/index/full64 XOR before final target. x3/x17 remain entry values; x1/x2 remain scratch until restore. SP and stack-save bytes differ from parent; diagnostic record remains a valid host-context snapshot of this version. Never label scratch x16 as a resolved guest target based on register number alone.',
 'Final PC/base and symbols must use eventual new ELF. Object-relative ranges/CFG are supplied now; parent absolute PCs must not be used to symbolize a future composition.'
 ],
 'limits':['No physical asynchronous capture/resume or fault injection run; Linux/QEMU functional banks plus emitted CFG and inherited platform contract only.','No claim that externally modified context, arbitrary longjmp from debugger or manual resume from fatal exception handler is supported.','No generic CFI/unwind certification beyond unchanged actual terminal diagnostic path; final linked addresses/ISA/startup remain later composition gates.','T1861 old RMIF activation restriction is not changed by this task.']}
put(O/'async-contract.json',asyncj)
# Isolated test artefacts, never replace real production-provider banks.
bank=read(O/'bank-results.json');boundary=read(O/'boundary-results.json');eq=read(O/'object-equivalence.json')
assert all(x['rc']==0 for x in bank['tests']);assert boundary['mutants_killed']==7
art=read(R/'out/night-20261201/I06-packed-cache/artifacts.json')
for k in ['nro','elf_final']:
 x=art[k];assert sha(R/x['path'])==x['sha256']
recipe=read(O/'compose-recipe.json');recipe.update(status='OBJECTS_READY_ISOLATED_BANKS_PASS',objects_ready=True,global_pass=False,delivery_classification='PARTIAL_DIAGNOSTIC',source_commit=read(O/'ON.receipt.json')['sources'][0]['commit'],substitution=[{'name':'bare_dispatch_guest.o','before':{'path':'out/night-20261201/packed-cache-asm/ON.o','sha256':sha(P/'ON.o')},'after':{'path':'out/night-20261201/indirect-hit-prologue/ON.o','sha256':sha(O/'ON.o')},'receipt':'out/night-20261201/indirect-hit-prologue/ON.receipt.json'}],evidence={n:sha(O/n) for n in ['bank-results.json','boundary-results.json','object-equivalence.json','stack-cfg.json','async-contract.json','ON.isa.json']},I06_unchanged=True,OFF_identity='Allocated sections, symbols and executable relocations identical; debug information differs due isolated source lines/path.',static_only_savings='3 instructions per packed hit (2 spill/load plus1 address ADD); no cycles/FPS claim',remaining_gates=['No composition authorized or performed; eventual link/check_nro/ISA/final layout/startup inherited gates','Inherited I06 objects not all source-to-object accredited; global_pass remains false'],limits=asyncj['limits'])
put(O/'compose-recipe.json',recipe)
print('CLOSED',recipe['status'],sha(O/'ON.o'),flush=True)
