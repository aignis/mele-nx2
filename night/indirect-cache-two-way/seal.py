from pathlib import Path
import json,re,subprocess,hashlib,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-cache-two-way';P=O.parent/'indirect-hit-prologue'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
dis=(O/'ON-disassembly.txt').read_text();inst={};syms={}
for line in dis.splitlines():
 m=re.match(r'^([0-9a-f]+) <([^>]+)>:',line)
 if m:syms[m[2]]=int(m[1],16)
 m=re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\S+)\s*(.*)',line)
 if m:inst[int(m[1],16)]=(m[2],m[3])
def dest(args):return int(re.search(r'(?:^|, )([0-9a-f]+) <',args)[1],16)
proof=[]
for sym in ['_recomp_indirect_call','_recomp_indirect_jump']:
 root=syms[sym];pending=[(root,0,[])];ends=[];allpc=set()
 while pending:
  pc,sp,path=pending.pop();assert pc not in path,'cycle';op,args=inst[pc];path=path+[pc];allpc.add(pc)
  if op=='sub' and args.startswith('sp, sp, #0x260'):
   assert sp==0;ends.append({'kind':'reject_to_SAVE','offsets':[hex(x-root) for x in path[:-1]],'instructions':len(path)-1});continue
  if op=='br':
   assert args=='x16' and sp==0;ends.append({'kind':'hit','offsets':[hex(x-root) for x in path],'instructions':len(path)});continue
  assert op in ['stp','ldp','adrp','add','ldar','cbnz','eor','and','ldr','mov','lsr','cbz','mrs','sub','str','b'],(pc,op,args)
  assert not args.startswith('x3,') and not args.startswith('x17,')
  if op=='stp':assert args=='x1, x2, [sp, #-16]!' and sp==0;sp=-16
  if op=='ldp':assert args=='x1, x2, [sp], #16' and sp==-16;sp=0
  assert sp in (-16,0)
  if op=='b':pending.append((dest(args),sp,path));continue
  if op in ['cbz','cbnz']:pending.append((dest(args),sp,path))
  pending.append((pc+4,sp,path))
 assert ends and {x['kind'] for x in ends}=={'hit','reject_to_SAVE'}
 proof.append({'symbol':sym,'root':hex(root),'reachable_instructions':len(allpc),'all_paths_balanced_SP16':True,'NZCV_x3_x17_untouched':True,'paths':ends})
# Full 13-instruction primary sequence matches I07 modulo mask and local branch destinations.
old=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',str(P/'ON.o')],text=True)
def primary(txt):
 lines=[];active=False
 for line in txt.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\S+)\s*(.*)',line)
  if not m:continue
  op,args=m[2],m[3]
  if op=='eor' and args=='x16, x0, x0, lsr #12':active=True
  if active:
   args=args.replace('#0xfff','#MASK').replace('#0x7ff','#MASK')
   if op in ('cbz','cbnz'):args=args.split(',')[0]+', TARGET'
   lines.append(op+' '+args)
   if len(lines)==13:return lines
assert primary(dis)==primary(old)
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
b,ss,sy,ph=ns['read'](O/'ON.o');packed=sy['recomp_indirect_packed_cache'];assert packed[4]==32768 and packed[3]%64==0 and ss['.bss'][8]>=64
counts={'units':'Dynamic emitted AArch64 instructions, hash EOR through decoded target ADD, excluding identical gates/spill/quota/exit. Reject counts end before shared restore.','I07_primary_hit':13,'SoA_primary_hit':13,'SoA_secondary_hit_primary_key_mismatch':21,'SoA_secondary_hit_primary_invalid_RVA':23,'I07_key_mismatch':8,'SoA_both_key_mismatch':15,'SoA_primary_invalid_RVA_secondary_key_mismatch':17,'SoA_primary_key_mismatch_secondary_invalid_RVA':17,'SoA_both_invalid_RVA':19,'fill_representable_different_primary':23,'fill_identical_primary_skip':21,'fill_I07_representable':19,'full_fast_macro_all_emitted_path_counts':[{'symbol':p['symbol'],'counts':sorted({(x['kind'],x['instructions']) for x in p['paths']})} for p in proof],'primary_sequence_normalized':primary(dis),'cycle_or_gain_claim':False,'SoA_tradeoff':'Secondary is 16KiB away and may incur extra cacheline/TLB residency costs; primary load unchanged. No AoS same-cacheline assumption.'}
put('emitted-counts.json',counts);put('stack-cfg.json',{'status':'PASS_ALL_EMITTED_CFG_PATHS','functions':proof,'storage':{'bytes':packed[4],'alignment':ss['.bss'][8],'hidden':packed[1]&3==2},'atomic_accesses':'Primary/secondary use X LDR; demotion/store X STR. No pair snapshot or cross-slot ordering assumed.'})
# Bind inherited weak-order litmus observations by exact hashes, do not claim new ARM execution.
model=R/'out/night-20261201/packed-cache-model/fixed64';lit=[]
for p in model.rglob('*.log'):
 if p.name not in ['atomic64.log','aba_reentry.log','prepublication.log'] and 'split_' not in p.name:continue
 obs=[x for x in p.read_text(errors='replace').splitlines() if x.startswith('Observation ')]
 if obs:lit.append({'path':str(p.relative_to(R)),'sha256':sha(p),'observations':obs})
assert lit
put('publication-model.json',{'status':'INHERITED_SINGLE_SLOT_LITMUS_AND_T1869_TWO_SLOT_MODEL','inherited_litmus':lit,'two_slot_model':{'path':'out/night-20261201/indirect-cache-two-way-recipe.json','sha256':sha(O.parent/'indirect-cache-two-way-recipe.json'),'checks':14480},'proof':'Per-slot invariant complete P(k,M(k)); copying old primary preserves invariant. Equal-primary skip only avoids redundant eviction. Independent slot stores and stale observations can lose/cache duplicates but cannot authorize wrong mapping. No set linearization/LRU guarantee. ASLR base and code immutable throughout guest lifetime; no live reset or C payload access.','limits':['QEMU functional stress cannot prove weak ordering/physical mapping','Single-word atomicity and trusted loader publication inherited; final effective ELF layout/lifetime must be recertified on any later composition']})
for x in json.loads((O/'bank-results.json').read_text())['tests']:assert x['rc']==0
assert json.loads((O/'boundary-results.json').read_text())['mutants_killed']==7
assert len(json.loads((O/'resolver-results.json').read_text())['tests'])==4
for mode in ['OFF','ON']:
 r=json.loads((O/(mode+'.receipt.json')).read_text());assert r['object']['sha256']==sha(O/(mode+'.o'))
recipe=json.loads((O/'compose-recipe.json').read_text());recipe.update(status='OBJECTS_READY_SOA_ISOLATED_BANKS_PASS',objects_ready=True,delivery_classification='PARTIAL_DIAGNOSTIC',source_commit=json.loads((O/'publication.json').read_text())['source_commit'],substitution=[{'name':'bare_dispatch_guest.o','before':{'path':'out/night-20261201/indirect-hit-prologue/ON.o','sha256':sha(P/'ON.o')},'after':{'path':'out/night-20261201/indirect-cache-two-way/ON.o','sha256':sha(O/'ON.o')},'receipt':'out/night-20261201/indirect-cache-two-way/ON.receipt.json'}],evidence={n:sha(O/n) for n in ['bank-results.json','boundary-results.json','resolver-results.json','emitted-counts.json','stack-cfg.json','publication-model.json','object-equivalence.json','ON.isa.json']},gain='UNKNOWN; primary13 exact, secondary21 after key mismatch; no physical distribution/timing claim',limits=['No link/NRO/FTP/SD; both I06/I07 retained','Real-provider banks Linux/QEMU and Linux TLS; Switch object instructions/ISA checked separately','Ranges bank uses inherited I02 rows as numeric vectors, not final I07 mapping proof','No physical async preemption/exception run; unchanged16-byte spill and full-context-resume contract inherited','Final full ELF ISA/startup/lifetime/row bounds/check_nro/independent review remain later gates; global_pass=false'])
put('compose-recipe.json',recipe)
# Preserve both parents by verification hashes; do not write either binary.
parents={}
for variant in ['I06-packed-cache','I07-hit-prologue']:
 v=json.loads((O.parent/variant/'verification.json').read_text());p=R/v['artifacts']['nro']['path'];actual=sha(p);assert actual==v['artifacts']['nro']['sha256'];parents[variant]={'sha256':actual,'path':str(p.relative_to(R))}
put('parent-preservation.json',parents)
put('disk-close.json',{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'vhdx_bytes':next(Path('/mnt/c/Users/halco/AppData/Local/Packages').glob('CanonicalGroupLimited.Ubuntu_*/LocalState/ext4.vhdx')).stat().st_size})
print('SEALED',sha(O/'ON.o'),'counts',counts['SoA_primary_hit'],counts['SoA_secondary_hit_primary_key_mismatch'],flush=True)
