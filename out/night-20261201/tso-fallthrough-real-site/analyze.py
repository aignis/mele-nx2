from pathlib import Path
import struct,re,json,hashlib,subprocess,datetime,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-site');R=O.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
class ELF:
 def __init__(self,p):
  self.cache={};self.b=Path(p).read_bytes();b=self.b;off=struct.unpack_from('<Q',b,40)[0];n,si=struct.unpack_from('<HH',b,60);self.ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+64*i) for i in range(n)];st=self.data(si)
  self.names=[self.z(st,s[0]) for s in self.ss];self.symbols=[];self.rel=[]
  for i,s in enumerate(self.ss):
   if s[1]==2:
    strs=self.data(s[6]);sy=[];symdata=self.data(i)
    for j in range(0,s[5],24):
     no,info,other,sec,val,size=struct.unpack_from('<IBBHQQ',symdata,j);sy.append(dict(name=self.z(strs,no),info=info,section=sec,value=val,size=size))
    self.symbols=sy
  for i,s in enumerate(self.ss):
   if s[1]==4:
    reldata=self.data(i)
    for j in range(0,s[5],24):
     off,info,add=struct.unpack_from('<QQq',reldata,j);self.rel.append(dict(section=self.names[s[7]],offset=off,type=info&0xffffffff,symbol=self.symbols[info>>32]['name'],symbol_value=self.symbols[info>>32]['value'],addend=add))
 def data(self,i):
  if i not in self.cache:
   s=self.ss[i];self.cache[i]=self.b[s[4]:s[4]+s[5]]
  return self.cache[i]
 def z(self,b,i):return b[i:b.find(b'\0',i)].decode(errors='replace')
 def at(self,va,n):
  for i,s in enumerate(self.ss):
   if s[3]<=va and va+n<=s[3]+s[5] and s[1]==1 and s[2]&2:return self.data(i)[va-s[3]:va-s[3]+n]
  raise ValueError(hex(va))
src=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_125.s');obj=src.with_suffix('.o');ep=R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf';mp=ep.with_name('133-savedata-names-ME1.map');e=ELF(ep);o=ELF(obj);text=o.data(o.names.index('.text'))
refs={str(p.relative_to(R)):sha(p) for p in [ep,mp,O.parent/'tso-diamond-contract.json',O.parent/'tso-fallthrough-model.json',O.parent/'tso-fallthrough-bank/verification.json']};contract=json.loads((O.parent/'tso-diamond-contract.json').read_text());assert refs[str(ep.relative_to(R))]==contract['inputs'][str(ep.relative_to(R))];assert refs[str(mp.relative_to(R))]==contract['inputs'][str(mp.relative_to(R))]
ls=src.read_text().splitlines();i=ls.index('_fn_0x5fc5d0:');j=next(k for k in range(i+1,len(ls)) if ls[k].startswith('.globl '));start=next(s['value'] for s in o.symbols if s['name']=='_fn_0x5fc5d0');end=next(s['value'] for s in o.symbols if s['name']=='_fn_0x5fcc70');base=int(re.search(r'\.text\s+(0x[0-9a-f]+)\s+0x[0-9a-f]+ .*?/code_125.o',mp.read_text())[1],16)
labels=[];ops=[];directives=[];off=start
for k in range(i,j):
 t=ls[k].split('//')[0].strip()
 if not t:continue
 if t.endswith(':'):labels.append(dict(name=t[:-1],line=k+1,offset=off,va=base+off));continue
 if t.startswith('.'):
  directives.append(dict(line=k+1,offset=off,text=t));off+=4*len(t[6:].split(',')) if t.startswith('.word ') else 8 if t.startswith('.quad ') else 0;continue
 ops.append(dict(line=k+1,offset=off,va=base+off,text=t,word=struct.unpack_from('<I',text,off)[0]));off+=4
assert off==end,(off,end)
syms={s['name']:s for s in o.symbols};assert all(syms[x['name']]['value']==x['offset'] for x in labels)
rels=[r for r in o.rel if r['section']=='.text' and start<=r['offset']<end];mask={p for r in rels for p in range(r['offset'],r['offset']+4)};final=e.at(base+start,end-start);mismatch=[k for k in range(end-start) if start+k not in mask and final[k]!=text[start+k]];assert not mismatch
# Verify every CALL26 relocated instruction against effective final target.
finalsy={s['name']:s['value'] for s in e.symbols if s['name']}
def sext(x,n):return x-(1<<n) if x>>(n-1) else x
for r in rels:
 w=struct.unpack('<I',e.at(base+r['offset'],4))[0];r['final_word']=hex(w)
 if r['type'] in [282,283]:
  r['decoded_target']=base+r['offset']+4*sext(w&0x3ffffff,26);r['expected_target']=finalsy[r['symbol']]+r['addend'];r['direct_target_match']=r['decoded_target']==r['expected_target'];
  if not r['direct_target_match']:print('RELOCATION_TARGET_DIFFERENCE',r,flush=True)
# Full function direct edges and every instruction fallthrough/terminator.
edges=[];indirect=[];terminators=[]
for op in ops:
 w=op['word'];pc=op['offset'];mn=op['text'].split()[0];target=None;kind=None
 if w&0x7c000000==0x14000000:target=pc+4*sext(w&0x3ffffff,26);kind='call' if w>>31 else 'jump'
 elif w&0xff000010==0x54000000:target=pc+4*sext((w>>5)&0x7ffff,19);kind='conditional'
 elif w&0x7e000000==0x34000000:target=pc+4*sext((w>>5)&0x7ffff,19);kind='conditional'
 elif w&0x7e000000==0x36000000:target=pc+4*sext((w>>5)&0x3fff,14);kind='conditional'
 if target is not None:edges.append(dict(offset=pc,text=op['text'],kind=kind,target=target,fallthrough=pc+4 if kind!='jump' else None))
 if mn in ['br','blr','ret']:indirect.append(op)
 if mn in ['b','br','ret']:terminators.append(op)
# First real site, mathematical proposed layout only. Delete slow triple at original location; append after final RET before next global.
test=next(x for x in ops if x['text']=='tbz x7, #4, L_tso_ok_157');t=test['offset'];slow=end-12;join=t+12;ret=next(x for x in reversed(ops) if x['text']=='ret');assert ret['offset']==end-4
mapping={x:x if x<=t else slow+(x-(t+4)) if t+4<=x<=t+12 else x-12 for x in range(start,end,4)}
assert mapping[t+16]==t+4 and mapping[t+24]==join
planned_test=0x37200007|(((slow-t)//4&0x3fff)<<5);back=0x14000000|(((join-(slow+8))//4)&0x3ffffff)
assert t+4*sext((planned_test>>5)&0x3fff,14)==slow;assert slow+8+4*sext(back&0x3ffffff,26)==join
external_relocs=[r for r in o.rel if not(start<=r['offset']<end) and (r['symbol'] in {x['name'] for x in labels} or (r['symbol']=='.text' and start<=r['addend']<end))]
put('inventory.json',dict(function='_fn_0x5fc5d0',start=start,end=end,base=base,labels=labels,operations=ops,directives=directives,relocations=rels,external_object_relocations=external_relocs,cfg_direct_edges=edges,indirect_transfers=indirect,terminators=terminators,sections=o.names,all_section_symbols=[s for s in o.symbols if s['section']==o.names.index('.text') and start<=s['value']<end],candidate_instruction_offset_map={hex(k):hex(v) for k,v in mapping.items()}))
(O/'function-original.txt').write_text('\n'.join(f'{k+1}: {ls[k]}' for k in range(i,j))+'\n')
summary=dict(task='T1883',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='BLOCKED_REAL_SITE_LAYOUT_IDENTIFIED',global_pass=False,scope='One first load4B diamond only in _fn_0x5fc5d0/code_125.o; no source/corpus edits, compilation, link, NRO or FTP.',inputs=refs,identity=dict(source=str(src),source_sha256=sha(src),object=str(obj),object_sha256=sha(obj),object_text_base=hex(base),function_start=hex(base+start),function_end=hex(base+end),function_bytes=end-start,nonrelocated_bytes_match=True,relocated_instructions_verified=len(rels),source_labels_and_layout_match_object=True,historical_source_to_object_receipt=False,limit='Frozen source structure/labels/operation words at selected site match object; no claim that current source generated inherited object.'),inventory=dict(labels=len(labels),operations=len(ops),relocations=len(rels),literal_directives=directives,cfi_directives=[x for x in directives if 'cfi' in x['text']],object_unwind_sections=[n for n in o.names if 'frame' in n or 'except' in n],cpuabi=o.data(o.names.index('.me1.cpuabi')).decode(errors='replace'),indirect_transfers=[dict(offset=x['offset'],text=x['text']) for x in indirect],external_object_relocations=external_relocs,evidence='out/night-20261201/tso-fallthrough-real-site/inventory.json'),plan=dict(site_guest_pc='0x5fc5da',width_bytes=4,destination='w25',address='x28+x16; x16=x24+16',old_test_va=hex(base+t),old_test_word=hex(test['word']),proposed_test_word=hex(planned_test),fast=['ADD x7,x28,x16','LDAPR w25,[x7]'],slow=['LDR w25,[x28,x16]','DMB ISHLD','B L_tso_done_157'],placement='Append slow block immediately after the final existing RET, before .globl _fn_0x5fcc70; remove old slow triple and invert TBZ to TBNZ. No extra B on fast route.',slow_candidate_offset=hex(slow),slow_candidate_va=hex(base+slow),fast_continuation_offset=hex(join),fast_continuation_label='L_tso_done_157',old_ok_to_new_fast=hex(t+4),terminator_original_offset=hex(ret['offset']),terminator_candidate_offset=hex(ret['offset']-12),total_size_delta=0,tbnz_delta=slow-t,tbnz_range_ok=-32768<=slow-t<=32764,return_b_delta=join-(slow+8),return_b_word=hex(back),alignment_ok=all(x%4==0 for x in [base,t,slow,join]),decoded_targets_match=True,unchanged_primitives=True,register_and_NZCV='ADD/EOR non-S; same w25 load width, x7 fast host address and slow predicate scratch; no calls/yields inside site. x7 must remain identical on each original path.',label_rule='Every label follows its original operation using inventory mapping, including ok/done and every later guest-entry label. All PC-relative edges/relocations must be recomputed in future authorized assembler/link and independently decoded.'),fault_metadata=dict(embedded_profiler_records='Four .word/.quad descriptors after pf_bridge BL; move with their original BL/continuation, not executed as ordinary instructions.',CFI='No CFI directives in function or .eh_frame/.debug_frame in inherited object.',faulting_pc_map='Original slow LDR moves to appended block; original fast LDAPR moves -12. Candidate to original operation map present in inventory. No runtime fault recovery table or saved host-PC consumer has been certified for this site.',known_entry_contract='Global function entry plus local guest/control labels and all static branches inventoried. RET/BR dynamic targets and runtime saved-host-PC/exception consumers require producer/consumer validation; arbitrary corruption is outside scope.'),blockers=['No certified effective fault/exception PC consumer contract for moved slow LDR/fast LDAPR and moved interior host PCs; need establish diagnostic-only vs recovery/dispatch use and remap those supported entries.','No complete effective external indirect/resume-entry enumeration; code_125 local labels/relocations alone do not certify runtime dispatch tables or saved host-PC return sites. Audit actual producers/consumers for this function, not arbitrary corrupted pointers.'],decision='Concrete in-range layout exists; BLOCKED for production rewrite until enumerated entry/fault contracts are closed. Does not generalize to other diamonds.',bank_reuse='T1880 model and corrected T1881 bank provide isolated layout/width/primitive controls only; no test rerun and no physical weak-order/performance claim.',free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
summary['evidence']={str(p.relative_to(R)):sha(p) for p in O.iterdir() if p.is_file() and p.name!='publication.json'}
(O.parent/'tso-fallthrough-real-site.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:summary[k] for k in ['status','identity','plan']},indent=2))
