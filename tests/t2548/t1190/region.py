"""Conservative closed-region and effective ARM64 flag-contract analysis.
The decoded operands describe guest values; the pinned original assembly decides
which physical flags survive its SkipFlags/materialization/carry normalization.
No opcode, source instruction, boundary or dispatch entry is guessed.
"""
import hashlib,json,re
from pathlib import Path
REVISION='4516e7a6b476ab149c8143f47bee4289a14f9aed'
FLAGS=frozenset(['N','Z','C','V','PF','AF'])
REG={}
for name,index in [('AX',19),('BX',20),('CX',21),('DX',22),('SI',23),('DI',24),('BP',25),('SP',26)]:
 for prefix,width in [('R',64),('E',32),('',16)]:REG[prefix+name]=(index,width)
for index in range(8,16):
 for suffix,width in [('',64),('L',32),('W',16),('B',8)]:REG['R'+str(index)+suffix]=(index,width)
for name,index in [('AL',19),('BL',20),('CL',21),('DL',22),('SIB',23),('DIB',24),('BPB',25),('SPB',26)]:REG[name]=(index,8)
SUPPORTED={'PUSH','POP','RET','VXORPS','VMOVUPS','CMOVG','SAR','MOV','MOVZX','LEA','NOP','PREFETCHT0','SETB','SETE','JMP','JE','JNE','JG','JBE','JA','JAE','JB','TZCNT','BTS','NOT','SHL','SHR','IMUL','ADD','SUB','CMP','DEC','INC','NEG','XOR','OR','AND','TEST'}
COND={'eq':{'Z'},'ne':{'Z'},'cs':{'C'},'hs':{'C'},'cc':{'C'},'lo':{'C'},'mi':{'N'},'pl':{'N'},'vs':{'V'},'vc':{'V'},'hi':{'C','Z'},'ls':{'C','Z'},'ge':{'N','V'},'lt':{'N','V'},'gt':{'N','V','Z'},'le':{'N','V','Z'}}
class Rejected(ValueError):pass
def require(ok,why):
 if not ok:raise Rejected(why)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cfg_digest(cfg):return hashlib.sha256(json.dumps(cfg,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def edges(i):
 if i['Op']=='RET':return []
 if i['Op'].startswith('J'):
  require(len(i['Args'])==1 and i['Args'][0]['Kind']=='rel','indirect branch requires target proof')
  t=i['End']+i['Args'][0]['Imm'];return [t] if i['Op']=='JMP' else [t,i['End']]
 require(i['Op']!='CALL','call boundary is not supported')
 return [i['End']]
def segments(source,entry,end):
 pattern=re.compile(r'^\s*// (0x[0-9a-f]+): ([^\n]*)$',re.M);matches=list(pattern.finditer(source));out={}
 for n,m in enumerate(matches):
  pc=int(m[1],16)
  if not entry<=pc<end:continue
  require(pc not in out,'duplicate original instruction PC')
  out[pc]=(m[2],source[m.end():matches[n+1].start() if n+1<len(matches) else len(source)])
 return out

def flag_contract(i,source,strict):
 op=i['Op'];p=i['PC'];mn=[];flips=[];conds=[]
 if strict and op in ['PUSH','POP','RET','VXORPS','VMOVUPS','CMOVG','SAR']:
  args=i['Args'] or []
  if op in ['PUSH','POP']:
   require(len(args)==1 and args[0]['Kind']=='reg' and REG.get(args[0]['Reg'],(0,0))[1]==64,'unsupported stack operand')
   x=REG[args[0]['Reg']][0]
   pattern=(r'sub x26, x26, #8\s+str x'+str(x)+r', \[x28, x26\]') if op=='PUSH' else (r'ldr x'+str(x)+r', \[x28, x26\]\s+add x26, x26, #8')
   require(re.fullmatch(r'\s*'+pattern+r'\s*',source),'uncovered stack lowering')
  elif op=='RET':
   require(not args and re.fullmatch(r'\s*ldr x16, \[x28, x26\]\s+add x26, x26, #8\s+ldr x30, \[sp\], #16\s+ret(?:\s+ldr x30, \[sp\], #16\s+ret)?\s*',source),'uncovered RET lowering')
  elif op=='CMOVG':
   require(len(args)==2 and all(a['Kind']=='reg' and a['Reg'] in REG for a in args),'uncovered CMOV operands')
   d,dw=REG[args[0]['Reg']];v,vw=REG[args[1]['Reg']];require(dw==vw and dw in [32,64],'uncovered CMOV width')
   prefix='w' if dw==32 else 'x'
   require(re.fullmatch(r'\s*csel '+prefix+str(d)+', '+prefix+str(v)+', '+prefix+str(d)+r', gt\s*',source),'uncovered CMOV lowering')
  elif op=='SAR':
   require(i['SkipFlags'] and not re.search(r'\b(?:subs|adds|rmif|cmn|tst)\b',source),'uncovered SAR flags')
 if strict:
  allowed={'add','adds','and','ands','asr','b','b.cc','b.cs','b.eq','b.gt','b.hi','b.ls','b.ne','bfi','bl','cbz','cfinv','clz','cmn','cmp','cset','eor','dmb','mvn','ldapr','ldaprb','ldp','ldr','ldrb','ldrh','lsl','lsr','mov','movz','movk','movn','movi','csel','ret','neg','nop','orr','prfm','rbit','rmif','smull','stlr','stlrh','stp','str','strb','strh','sub','subs','tbz','tst','ubfx'}
  for line in source.splitlines():
   encoded=re.match(r'^\s+([a-z][a-z0-9.]*)(?:\s|$)',line)
   if encoded:require(encoded[1] in allowed,'unrecognized ARM64 lowering '+encoded[1])
  require(not re.search(r'\.(?:inst|word|long)\b',source),'opaque assembly encoding requires review')
  require(all(x=='_recomp_guest_context_v2' for x in re.findall(r'\bbl\s+(\S+)',source)),'unknown assembly helper call')
 for n,line in enumerate(source.splitlines()):
  m=re.match(r'\s*([a-z][a-z0-9.]*)\s*(.*)',line)
  if not m:continue
  x,oper=m.groups()
  if x in ['adds','subs','ands','cmp','cmn','tst','rmif','cfinv','msr','ccmp','ccmn','adcs','sbcs','negs','fcmpe','fcmp','axflag','xaflag','setf8','setf16']:mn.append(x)
  if x=='cfinv':flips.append(n)
  if x in ['cset','csetm','csel','csinc','csinv','csneg','cinc','cinv','cneg','fcsel']:conds.append(oper.rsplit(',',1)[-1].strip())
  if x.startswith('b.'):conds.append(x[2:])
 require(all(c in COND for c in conds),'unknown physical flag condition at '+hex(p))
 pf=bool(re.search(r'strb \w+, \[x6, #0x9c\]',source));af=bool(re.search(r'strb \w+, \[x6, #0x9d\]',source))
 if strict:require(not re.search(r'strb (?!w[45],)[^\n]*#0x9[cd]\]',source),'unrecognized PF/AF materialization')
 writers=[m for m in mn if m!='cfinv'];kind='preserve';defs=set();uses=set().union(*(COND[c] for c in conds)) if conds else set()
 if writers:
  if op in ['ADD','SUB','CMP','NEG']:
   require(writers==(['adds'] if op=='ADD' else ['subs']),'unsupported arithmetic flag lowering at '+hex(p));kind='add' if op=='ADD' else 'sub';defs.update(['N','Z','C','V'])
  elif op in ['INC','DEC']:
   require(writers==(['adds','rmif'] if op=='INC' else ['subs','rmif']) and re.search(r'rmif x2, #63, #2',source),'unsupported partial-carry lowering');kind='inc' if op=='INC' else 'dec';defs.update(['N','Z','V']);uses.add('C')
  elif op in ['AND','OR','XOR','TEST']:
   require(writers in [['tst'],['ands']],'unsupported logical flag lowering');kind='logical';defs.update(['N','Z','C','V'])
  elif op in ['SHL','SHR']:
   immediate = re.fullmatch(r'SHR (R(?:[89]|1[0-5])|RAX|RBX|RCX|RDX|RSI|RDI), (0x[0-9a-f]+)', i['Text'])
   if immediate:
    reg=immediate[1];count=int(immediate[2],16)&63;index=REG[reg][0]
    require(count>0,'zero count immediate requires preserve contract')
    expected=f'lsr x0, x{index}, #{count}\n    ubfx x2, x{index}, #{count-1}, #1\n    ubfx x3, x{index}, #63, #1\n    orr x2, x3, x2, lsl #1\n    cmn xzr, x0\n    rmif x2, #0, #3\n    mov x{index}, x0'
    require(' '.join(source.split())==' '.join(expected.split()),'uncovered immediate SHR lowering')
    kind='shr-immediate64';defs.update(['N','Z','C','V'])
   else:
    require(writers==['cmn','rmif'] and 'cbz w1, L_shift_' in source and 'rmif x2, #0, #3' in source,'unsupported shift flag lowering');kind='shift';uses.update(FLAGS-{'AF'});defs.update(['N','Z','C','V'])
  elif op=='BTS':
   require(writers==['rmif'] and 'rmif x2, #63, #2' in source,'unsupported BTS flag lowering');kind='bit';defs.add('C')
  elif op=='IMUL':
   require(writers==['cmp','rmif'] and 'cmp x0, w0, sxtw' in source and 'orr w2, w2, w2, lsl #1' in source,'unsupported IMUL physical flags');kind='imul32';defs.update(['N','Z','C','V'])
  elif strict:raise Rejected('uncovered flag writer '+op+' '+hex(p))
  else:defs.update(['N','Z','C','V']);kind='outside_unemitted'
 # Incoming flag uses respect the effective lowering's instruction order:
 # cset after a local cmp reads that cmp,not the region's incoming flags.
 produced=set();incoming=set()
 for line in source.splitlines():
  m=re.match(r'\s*([a-z][a-z0-9.]*)\s*(.*)',line)
  if not m:continue
  x,operand=m.groups();need=set()
  if x=='cfinv':need={'C'}
  elif x.startswith('b.'):need=COND.get(x[2:],set())
  elif x in ['cset','csetm','csel','csinc','csinv','csneg','cinc','cinv','cneg','fcsel']:need=COND.get(operand.rsplit(',',1)[-1].strip(),set())
  incoming.update(need-produced)
  if x in ['adds','subs','ands','cmp','cmn','tst','msr','negs']:produced.update(['N','Z','C','V'])
  elif x=='cfinv':produced.add('C')
  elif x=='rmif':
   mask=int(operand.rsplit('#',1)[-1],0)
   produced.update(name for bit,name in enumerate(['V','C','Z','N']) if mask&(1<<bit))
 uses=incoming
 if pf:defs.add('PF')
 if af:defs.add('AF')
 if flips:uses.add('C');defs.add('C')
 if strict:
  require(not pf or op in ['ADD','SUB','CMP','NEG','INC','DEC','XOR','OR','AND','TEST','SHL','SHR'],'uncovered PF producer')
  require(not af or op in ['ADD','SUB','CMP','NEG','INC','DEC'],'uncovered AF producer')
  require(len(flips)<=1,'multiple carry normalizations require review')
  if op.startswith('J'):
   target=i['End']+i['Args'][0]['Imm'];branches=re.findall(r'\bb\.([a-z]+)\s+L_fn_0x[0-9a-f]+_loc_0x([0-9a-f]+)',source)
   if op=='JMP':require(not branches and re.search(r'\bb\s+L_fn_0x[0-9a-f]+_loc_'+hex(target)+r'\b',source),'uncovered jump target')
   else:require(len(branches)==1 and int(branches[0][1],16)==target,'uncovered conditional target')
  if writers and op not in ['BTS','IMUL']:require(pf,'uncovered NZCV-only lowering')
  if i['SkipFlags']:require(not writers and not pf and not af,'SkipFlags contradicts effective original')
 branch=next(iter(re.findall(r'\bb\.([a-z]+)\s+L_fn_',source)),None)
 setcond=next(iter(re.findall(r'\bcset w16, ([a-z]+)',source)),None)
 # Dynamic shifts may preserve every incoming flag when the count is zero.
 must=defs.copy()
 if kind=='shift':must=set()
 return dict(kind=kind,defines=sorted(defs),must_define=sorted(must),uses=sorted(uses),pf=pf,af=af,carry_flip=bool(flips),shift_carry_inverted=bool(re.search(r'eor x2, x2, #1',source)),branch_condition=branch,set_condition=setcond,SkipFlags=i['SkipFlags'],original_sha256=hashlib.sha256(source.encode()).hexdigest(),nzcv_instructions=mn)

def reg_contract(i,strict):
 reads={};writes={};op=i['Op'];args=i['Args'] or []
 if not strict and op not in SUPPORTED:return dict(reads={str(x):(1<<64)-1 for x in sorted({v[0] for v in REG.values()})},writes={})
 def read(name):
  if name in ('','Reg(0)','RIP'):return
  if op in ['VXORPS','VMOVUPS'] and re.fullmatch(r'[XY](?:[0-9]|1[0-5])',name):
   q=int(name[1:]);slots=[32+q*2,33+q*2]+([64+q*2,65+q*2] if name[0]=='Y' else [])
   for k in slots:reads[str(k)]=(1<<64)-1
   return
  if name not in REG:
   require(not strict,'unsupported register '+name);return
  x,w=REG[name];reads[str(x)]=reads.get(str(x),0)|((1<<w)-1)
 def operand(a):
  if a['Kind']=='reg':read(a['Reg'])
  if a['Kind']=='mem':read(a['Base']);read(a['Index'])
 if op in ['JMP','JE','JNE','JG','JBE','JA','JAE','JB','RET','NOP','PREFETCHT0']:pass
 elif op in ['MOV','MOVZX','LEA','SETB','SETE','POP']:
  if args and args[0]['Kind']=='mem':operand(args[0])
  for a in args[1:]:operand(a)
 else:
  for a in args:operand(a)
 if op=='VXORPS':
  require(args[0]['Kind']=='reg' and re.fullmatch(r'[XY](?:[0-9]|1[0-5])',args[0]['Reg']),'unsupported SIMD destination')
  q=int(args[0]['Reg'][1:])
  for k in [32+q*2,33+q*2,64+q*2,65+q*2]:writes[str(k)]=(1<<64)-1
 if op=='CMOVG':operand(args[0])
 if op in ['PUSH','POP','RET']:read('RSP');writes['26']=(1<<64)-1
 if args and args[0]['Kind']=='reg' and op not in ['CMP','TEST','PUSH','RET','VXORPS','VMOVUPS'] and not op.startswith('J'):
  if args[0]['Reg'] in REG:
   x,w=REG[args[0]['Reg']];writes[str(x)]=(1<<(64 if w==32 else w))-1
 if strict:
  for a in args:
   require(a['Kind'] in ['reg','mem','imm','rel'],'uncovered operand kind')
   if a['Kind']=='reg':require(a['Reg'] in REG or (op in ['VXORPS','VMOVUPS'] and re.fullmatch(r'[XY](?:[0-9]|1[0-5])',a['Reg'])),'uncovered subregister '+a['Reg'])
   if a['Kind']=='mem':
    require(a['Base'] in REG or a['Base'] in ['RIP','','Reg(0)'],'uncovered base')
    require(a['Index'] in REG or a['Index'] in ['','Reg(0)'],'uncovered index')
    require(a['Scale'] in [0,1,2,4,8],'invalid index scale')
 return dict(reads=reads,writes=writes)

def analyze(cfg,spec,source,dispatch):
 require(cfg['decoder_revision']==REVISION,'decoder revision mismatch')
 require(cfg_digest(cfg)==spec['decoded_cfg_sha256'],'decoded operand/CFG identity mismatch')
 require(digest(source)==spec['source_sha256'],'original source hash mismatch')
 require(cfg['code_sha256']==spec['code_sha256'],'decoded code hash mismatch')
 ins=[i for b in cfg['blocks'] for i in b['Instructions']];by={i['PC']:i for i in ins};require(len(by)==len(ins),'duplicate instruction')
 lo,hi=spec['entry'],spec['end'];whole=spec.get('boundary')=='whole-function-ret';sel={p for p in by if lo<=p<hi};require(lo in sel and (hi in by or whole and lo==cfg['entry'] and hi==cfg['end']),'unaligned region boundary')
 if whole:require(lo==cfg['entry'] and hi==cfg['end'] and sel==set(by),'incomplete whole-function extent')
 require(len(sel)>0,'empty region');succ={p:edges(i) for p,i in by.items()}
 require(all(t in by for es in succ.values() for t in es),'unknown full-function successor')
 entries=sorted({t for p,es in succ.items() for t in es if p not in sel and t in sel});exits=sorted({t for p in sel for t in succ[p] if t not in sel})
 require(entries==([] if whole else [lo]),'uncovered interior entry '+repr(entries));require(exits==spec['exits'],'uncovered region exit '+repr(exits))
 require(all(by[p]['End']==lo and not (by[p]['Op'].startswith('J') and lo==by[p]['End']+by[p]['Args'][0]['Imm']) for p,es in succ.items() if p not in sel and lo in es),'non-fallthrough entry needs another selector bridge')
 require(exits==([] if whole else [hi]),'current preserved ABI adapter supports exactly the fallthrough exit')
 if whole:
  require(all(by[p]['Op']=='RET' for p in sel if not succ[p]),'whole-function terminal must be RET')
  require(any(by[p]['Op']=='RET' for p in sel),'missing RET')
 seen=set();todo=[lo]
 while todo:
  p=todo.pop()
  if p in seen or p not in sel:continue
  seen.add(p);todo+=succ[p]
 require(seen==sel,'unreachable region instruction')
 raw=Path(source).read_text();ss=segments(raw,cfg['entry'],cfg['end']);require(set(ss)==set(by),'decoded/original PC inventory mismatch')
 if whole:
  ss={p:(text,re.split(r'\n\s*\.globl ',body,maxsplit=1)[0]) for p,(text,body) in ss.items()}
 for p in by:require(ss[p][0]==by[p]['Text'],'decoded/original text mismatch '+hex(p))
 exposed={int(x,16) for x in re.findall(r'0x([0-9a-fA-F]+)',Path(dispatch).read_text())}
 require(not any(p in exposed for p in sel if not whole or p!=lo),'dispatcher exposes an uncovered replacement entry')
 # A local label cannot be externally resolved from another source object unless
 # exported. Audit this source's external direct references and global symbols.
 start=raw.index('_fn_'+hex(cfg['entry'])+':');m=re.search(r'\n\s*\.globl ',raw[start+1:]);finish=start+1+m.start() if m else len(raw)
 outside=raw[:start]+raw[finish:]
 for x in re.findall(r'\bL_fn_'+hex(cfg['entry'])+r'_loc_(0x[0-9a-f]+)',outside):require((int(x,16) not in sel or whole and int(x,16)==lo),'outside function enters interior')
 for x in re.findall(r'^\s*\.(?:global|globl)\s+(\S+)',raw,re.M):
  pcs=re.findall(r'0x[0-9a-f]+',x)
  require(not pcs or (int(pcs[-1],16) not in sel or whole and x=='_fn_'+hex(lo)),'exported interior entry')
 contracts={p:flag_contract(i,ss[p][1],p in sel) for p,i in by.items()};regs={p:reg_contract(i,p in sel) for p,i in by.items()}
 for p in sel:require(by[p]['Op'] in SUPPORTED,'unsupported opcode '+by[p]['Op'])
 live={p:set() for p in by};rlive={p:{} for p in by}
 changed=True
 while changed:
  changed=False
  for p in reversed(sorted(by)):
   f=set().union(*(live[t] for t in succ[p])) if succ[p] else set(FLAGS)
   f=set(contracts[p]['uses'])|(f-set(contracts[p]['must_define']))
   rr={}
   for t in succ[p]:
    for k,v in rlive[t].items():rr[k]=rr.get(k,0)|v
   if not succ[p]:rr={str(x):(1<<64)-1 for x in sorted({v[0] for v in REG.values()}|({16}|set(range(32,96)) if whole else set()))}
   rr={k:v&~regs[p]['writes'].get(k,0) for k,v in rr.items()}
   for k,v in regs[p]['reads'].items():rr[k]=rr.get(k,0)|v
   rr={k:v for k,v in rr.items() if v}
   if f!=live[p] or rr!=rlive[p]:live[p]=f;rlive[p]=rr;changed=True
 out=[]
 for p in sorted(sel):
  i=by[p];out.append(dict(memory_ordered_eligible=bool(re.search(r'\b(?:ldaprb?|stlrh?)\b',ss[p][1])) and i['MemBytes'] in ([1,2,4,8] if whole else [1,2,4]),instruction=i,flags=contracts[p],registers=regs[p],flag_live_in=sorted(live[p]),register_live_in={k:hex(v) for k,v in rlive[p].items()},successors=succ[p]))
 return dict(schema='closed-cpp-region-v1',entry=lo,end=hi,boundary=spec.get('boundary','region'),entries=([lo] if whole else entries),exits=exits,instructions=out,flag_live_in=sorted(live[lo]),flag_live_out=sorted(FLAGS) if whole else sorted(set().union(*(live[p] for p in exits))),register_live_in={k:hex(v) for k,v in rlive[lo].items()},register_live_out=({str(x):hex((1<<64)-1) for x in sorted({v[0] for v in REG.values()}|{16}|set(range(32,96)))} if whole else {k:hex(v) for k,v in rlive[hi].items()}),exported_flags=sorted(FLAGS),decoded_cfg_sha256=cfg_digest(cfg),source_sha256=digest(source),dispatch_sha256=digest(dispatch),code_sha256=cfg['code_sha256'],decoder_revision=REVISION,limits=['Raw ARM64 NZCV plus separately materialized PF/AF are the replacement contract; no hardcoded exit flag values.','Subregister writes are modeled explicitly:32-bit zero extension,8/16-bit preservation; high-byte registers are rejected.','All six flags are conservatively exported even when downstream liveness is narrower.','A closed fallthrough region or complete function ending in audited RET; no indirect branches,calls,atomics or unrecognized lowering. SIMD is limited to register XOR and unaligned stores.'])
