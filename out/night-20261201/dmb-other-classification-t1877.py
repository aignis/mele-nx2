from pathlib import Path
import importlib.util,hashlib,json,struct,bisect,re,collections,gzip,datetime,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';D=O/'dmb-other-classification';D.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('prior',R/'out/barriers133/context-exclusivity/analyze_barriers133.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
elf=m.ELF_PATH.read_bytes();assert hashlib.sha256(elf).hexdigest()=='3105188b5f63864de1a4ab35ffe84c190edc41bee8173031e21a6492e17404a6'
inv=json.loads(m.INV_PATH.read_text());recipe=json.loads((R/'out/barriers133/compose-stack.json').read_text());assert sha(m.MAP_PATH)==inv['inputs']['map_sha256']
sec,fns,maps=m.parse_elf_structure(elf);ranges,_=m.parse_map_corpus_and_dispatch(m.MAP_PATH);fv=[x[0] for x in fns];mv=[x[0] for x in maps];rv=[x[0] for x in ranges];off=sec[4]-sec[3]
def w(a):return struct.unpack_from('<I',elf,off+a)[0]
def code(a):
 i=bisect.bisect_right(mv,a)-1;return i>=0 and maps[i][1]
def loc(a):
 i=bisect.bisect_right(rv,a)-1;f=bisect.bisect_right(fv,a)-1
 return ranges[i][2],fns[f][1],fns[f][0]
counts=collections.Counter();opts=collections.defaultdict(collections.Counter);objs=collections.defaultdict(collections.Counter);samples=collections.defaultdict(list);sites=[];all_dmb=0;ctx=0;diamond=0;paired_rest=0
for lo,hi,obj in ranges:
 for match in re.finditer(rb'\xbf[\x30-\x3f]\x03\xd5',elf[off+lo:off+hi]):
  a=lo+match.start()
  if a%4 or not code(a):continue
  q=w(a);all_dmb+=1
  dia=(q==m.W_DMB_ISHLD and a>=lo+8 and a+12<hi and w(a-8)==m.W_TBZ_W7_4_P16 and m.is_ldr_x28_x16(w(a-4)) and w(a+4) in (m.W_B_P12,m.W_B_P16) and w(a+8)==m.W_ADD_X7_X28_X16 and m.is_ldapr_x7(w(a+12))) or (q==m.W_DMB_ISH and a>=lo+4 and a+16<hi and w(a-4)==m.W_TBZ_W7_4_P16 and m.is_str_x28_x16(w(a+4)) and w(a+8) in (m.W_B_P12,m.W_B_P16) and w(a+12)==m.W_ADD_X7_X28_X16 and m.is_stlr_x7(w(a+16)))
  if dia:diamond+=1;continue
  if q==m.W_DMB_ISH and a+4<hi and m.is_host_ctx_flag_strb(w(a+4)):ctx+=1;continue
  access=None;end=a
  if q==m.W_DMB_ISHLD and a>=lo+4 and m.is_ldr_x28_x16(w(a-4)):access='load';end=a-4
  elif q==m.W_DMB_ISH and a+4<hi and m.is_str_x28_x16(w(a+4)):access='store'
  if access is None:cat='standalone_or_other'
  else:
   base=None;imm=False
   for back in range(1,5):
    p=end-back*4
    if p<lo:break
    z=w(p);b=m.is_mov_x16_reg(z)
    if b is not None:base=b;break
    if m.is_add_sub_imm_x16_x16(z) or m.is_add_sub_reg_x16(z):continue
    if m.is_movz_movk_movn_x16(z):imm=True;continue
    break
   if base in (25,26):paired_rest+=1;continue
   cat='other_gpr_base' if base is not None else 'imm_or_rip_base' if imm else 'access_unrecognized_base'
  counts[cat]+=1;opts[cat][m.dmb_opt(q)]+=1;objs[obj][cat]+=1;sites.append((a,cat,obj))
  if len(samples[cat])<4:samples[cat].append(a)
expected={'standalone_or_other':106119,'access_unrecognized_base':20147,'imm_or_rip_base':47,'other_gpr_base':6};assert dict(counts)==expected,(counts,expected)
assert all_dmb==2069073 and ctx==64910 and diamond==1474760 and paired_rest==403084,(all_dmb,ctx,diamond,paired_rest)
print('RECONCILED',dict(counts),'PF_AF',ctx,flush=True)
# Only explicit integer register/immediate encodings. No memory, branch, system, FP, hint or unknown encoding accepted.
def regonly(z):
 return ((z&0x1f800000) in (0x11000000,0x12000000,0x12800000,0x13000000,0x13800000) or (z&0x1f000000)==0x0a000000 or (z&0x1f200000) in (0x0b000000,0x0b200000) or (z&0x1fe0fc00)==0x1a000000 or (z&0x1fe00000)==0x1a800000)
def blocked(z):
 g=(z>>25)&15
 if (g&5)==4:return 'memory_including_context_PF_AF'
 if g in (10,11):return 'control_or_system'
 return 'unknown_or_unapproved_consumer'
pairs=[];reject=collections.Counter();reject_examples={};site_lookup={a:cat for a,cat,_ in sites};gap_hist=collections.Counter()
for a,cat,obj in sites:
 reason='window_limit_64_instructions';end=None
 for n in range(1,66):
  b=a+n*4
  if b>=sec[3]+sec[5] or not code(b) or loc(b)[0]!=obj or loc(b)[2]!=loc(a)[2]:reason='object_function_or_mapping_boundary';break
  z=w(b)
  if m.is_dmb(z):
   if z!=w(a):reason='different_dmb_option';break
   end=b;reason='local_identical_pair';break
  if not regonly(z):reason=blocked(z);break
 if end:
  pairs.append({'first_va':hex(a),'second_va':hex(end),'first_category':cat,'second_category':site_lookup.get(end,'outside_other_bucket'),'object':obj,'function':loc(a)[1],'option':m.dmb_opt(w(a)),'intervening_words':[hex(w(t)) for t in range(a+4,end,4)],'status':'LOCAL_PATTERN_ONLY_CFG_ENTRY_PROOF_REQUIRED'});gap_hist[(end-a)//4-1]+=1
 else:
  reject[reason]+=1
  if reason not in reject_examples:reject_examples[reason]={'va':hex(a),'blocked_va':hex(b),'word':hex(z) if b<sec[3]+sec[5] else None,'object':obj,'function':loc(a)[1]}
assert len(pairs)+sum(reject.values())==126319
print('LOCAL_PAIRS',len(pairs),'EXCLUSIONS',dict(reject),flush=True)
with gzip.open(D/'sites.tsv.gz','wt') as f:
 f.write('va\tcategory\tobject\tfunction\tdmb_word\n')
 for a,cat,obj in sites:f.write(f'{a:#x}\t{cat}\t{obj}\t{loc(a)[1]}\t{w(a):#x}\n')
(D/'local-pairs.json').write_text(json.dumps(pairs,indent=2)+'\n')
# Targeted examples only, never a new complete disassembly.
examples=[]
for cat,aa in samples.items():
 for a in aa[:2]:examples.append({'category':cat,'va':hex(a),'object':loc(a)[0],'function':loc(a)[1]})
for p in pairs[:5]:examples.append({'category':'local_pair','va':p['first_va'],'second_va':p['second_va'],'object':p['object'],'function':p['function']})
for reason,e in reject_examples.items():examples.append(dict(e,category=reason))
for i,e in enumerate(examples):
 a=int(e['va'],16);hi=max(a+28,int(e.get('second_va','0'),16)+8)
 out=subprocess.check_output([m.OBJDUMP,'-d','--no-show-raw-insn',f'--start-address={max(0,a-20)}',f'--stop-address={hi}',str(m.ELF_PATH)],text=True)
 (D/f'example-{i:02}.txt').write_text(out);e['disassembly']=f'out/night-20261201/dmb-other-classification/example-{i:02}.txt'
result={'task':'T1877','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'CLASSIFIED_LOCAL_PATTERNS_ONLY','global_pass':False,'mode':'Reuse prior category predicates and ELF/map indexes; direct byte search, no full instruction listing; targeted disassembly only','inputs':{str(p.relative_to(R)):sha(p) for p in [m.ELF_PATH,m.MAP_PATH,m.INV_PATH,R/'out/barriers133/compose-stack.json',Path(m.__file__)]},'counts':{'elf_dmb':2069122,'non_corpus':49,'corpus':all_dmb,'tso_diamond':diamond,'stack_selected_historical_not_privacy_proof':374824,'rbp_unproven':25735,'stack_variable':2525,'context_PF_AF_retained':ctx,'other':sum(counts.values()),'other_categories':dict(counts),'other_by_option':{k:dict(v) for k,v in opts.items()}},'reconciliation':{'corpus_sum':1474760+374824+25735+2525+64910+126319,'other_sum':sum(counts.values()),'exact_match_existing_inventory':True},'per_object':{k:dict(v) for k,v in sorted(objs.items())},'local_pairs':{'count':len(pairs),'intervening_instruction_histogram':dict(sorted(gap_hist.items())),'list':'out/night-20261201/dmb-other-classification/local-pairs.json','exclusions':dict(reject),'scope':'Start at every other-category barrier; scan up to64 intervening instructions in same corpus object/function and mapping code. Only allowlisted integer register/immediate instructions; identical DMB option required. Forward local candidates, not removable barriers.','cfg':'Incoming branch/indirect/resume/exception entries between barriers not certified; second barrier may serve a path bypassing first. Need all-entry proof before any removal.','max_elimination_claim':0},'examples':examples,'semantic_limits':['Standalone means no recognized adjacent guest memory access, not an actual fence classification or absence of context memory.','Unknown base is a bounded four-instruction syntactic address recognizer; no alias/privacy inference.','No TLS/RBP/SP privacy assumption. All64910 context PF/AF barriers retained; context loads/stores reject local sequence.','No source-to-object provenance claim for inherited inputs; addresses bound to exact ELF/map only.','Static counts are not dynamic frequency, cost or performance benefit.','No patch, compile, link, NRO, FTP or production modification.'], 'required_tests':['Independent AArch64 decode of every intervening word, exact raw DMB option/domain and no hidden system/exception effects.','All-entry CFG proof for second barrier including direct, indirect, local labels, resume and exception paths; only a dominating same-option first DMB permits considering removal of second.','Architectural memory-model/litmus proof with shared/context/PF_AF accesses outside sequence; preserve all externally observable ordering and possible fault paths.','Mutation-controlled functional/concurrency regression; exact per-object receipt and final ELF linkage/ISA before any separately authorized production pilot.','Physical profile/frequency required to prioritize; no performance inference from inventory.'],'evidence':{str(p.relative_to(R)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in D.iterdir() if p.is_file()}}
(O/'dmb-other-classification.json').write_text(json.dumps(result,indent=2)+'\n');print('WROTE',O/'dmb-other-classification.json',flush=True)
