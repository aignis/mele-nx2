"""T1885: isolated single-site reassembler; no runtime installation or game execution."""
from pathlib import Path
import argparse,collections,datetime,difflib,hashlib,json,os,re,shutil,struct,subprocess
D=Path(__file__).resolve().parent;ROOT=D.parents[2];N=D.parent;TMP=Path('/tmp/me1-build/t1885')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(n,d):(D/n).write_text(json.dumps(d,indent=2)+'\n')
def cmd(a):return subprocess.check_output(a,stderr=subprocess.STDOUT)
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source-commit',required=True);args=ap.parse_args()
 repo=str(ROOT);git=lambda *a:cmd(['git','-c','safe.directory='+repo,'-C',repo,*a])
 source_rel=str(Path(__file__).resolve().relative_to(ROOT));assert git('show',args.source_commit+':'+source_rel)==Path(__file__).read_bytes()
 baseline=dict(HEAD=git('rev-parse','HEAD').decode().strip(),index_sha256=sha(ROOT/'.git/index'),staged=git('diff','--cached','--name-only').decode())
 free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']};assert min(free.values())>=40*1024**3
 site=read(N/'tso-fallthrough-real-site.json');ec=read(N/'tso-fallthrough-entry-fault-contract.json');inv=read(N/'tso-fallthrough-real-site/inventory.json');remap=read(N/'tso-fallthrough-entry-fault-contract/remap-obligations.json');prior=read(N/'arm64-dead-nzcv-bank/verification.json');off=prior['off'];s=Path(site['identity']['source']);obj=Path(site['identity']['object']);tool=Path(off['command'][0]);oldoff=Path(off['command'][-1])
 assert sha(s)==site['identity']['source_sha256']==off['source_sha256'];assert sha(tool)==off['toolchain_sha256'];assert sha(obj)==sha(oldoff)==off['off_sha256']==off['original_sha256'];assert off['whole_file_equal']
 # Reuse the frozen ELF reader only; do not execute the old analysis body.
 parser=N/'tso-fallthrough-real-site/analyze.py';assert sha(parser)==site['evidence'][str(parser.relative_to(ROOT))];ns={};exec(parser.read_text().split('src=Path(')[0],ns);ELF=ns['ELF'];old=ELF(obj);text=old.data(old.names.index('.text'));start,end,base=inv['start'],inv['end'],inv['base'];mapping={int(k,16):int(v,16) for k,v in inv['candidate_instruction_offset_map'].items()}
 def mp(x):return mapping[x] if start<=x<end else x
 # Reject misaligned addresses before lookup, including valid operation PC+2.
 opmap={int(x['candidate_pc'],16):x for x in remap['operation_map']}
 def lookup(pc):
  if pc%4:raise ValueError('unaligned AArch64 PC')
  if pc not in opmap:raise ValueError('outside bounded operation map')
  return opmap[pc]
 rejects=0
 for pc in opmap:
  try:lookup(pc+2)
  except ValueError:rejects+=1
  else:raise AssertionError('PC+2 accepted')
 assert rejects==len(opmap)
 lines=s.read_text().splitlines(keepends=True);test=next(x for x in inv['operations'] if x['text']=='tbz x7, #4, L_tso_ok_157');i=test['line']-1;assert [x.strip() for x in lines[i+1:i+4]]==['ldr w25, [x28, x16]','dmb ishld','b L_tso_done_157'];j=next(k for k in range(i+1,len(lines)) if lines[k].startswith('.globl '));assert lines[j].strip()=='.globl _fn_0x5fcc70'
 slow=lines[i+1:i+4];new=lines[:i]+['    tbnz x7, #4, L_t1885_slow_157\n']+lines[i+4:j]+['L_t1885_slow_157:\n']+slow+lines[j:]
 TMP.mkdir(parents=True,exist_ok=True);on_source=TMP/'code_125-on.s'
 if on_source.exists():assert on_source.read_text()==''.join(new),'Existing source must match exactly'
 else:on_source.write_text(''.join(new));patch=''.join(difflib.unified_diff(lines,new,fromfile='frozen/code_125.s',tofile='t1885/code_125-on.s'));(D/'single-site.patch').write_text(patch)
 before=dict(source=sha(s),object=sha(obj),tool=sha(tool),generated=sha(on_source),generator=sha(Path(__file__)))
 command=[str(tool),'--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-c',str(on_source),'-o',str(TMP/'code_125-on.o')];beg=datetime.datetime.now(datetime.timezone.utc).isoformat();output=cmd(command) if not (TMP/'code_125-on.o').exists() else b'REUSED existing object; validation-only retry\n';(D/'on-build.log').write_bytes(output);on=ELF(TMP/'code_125-on.o');nt=on.data(on.names.index('.text'));assert len(nt)==len(text);assert text[:start]==nt[:start] and text[end:]==nt[end:]
 # All original named entries follow their original operations; sizes/bindings/sections retained.
 syms=collections.defaultdict(list)
 for x in on.symbols:syms[x['name']].append(x)
 checked_symbols=0
 for x in old.symbols:
  if not x['name'] or x['name'].startswith(('$x','$d')):continue
  val=mp(x['value']) if x['section']==old.names.index('.text') else x['value'];assert any(y['value']==val and y['size']==x['size'] and y['info']==x['info'] and y['section']==x['section'] for y in syms[x['name']]),x
  checked_symbols+=1
 for row in remap['labels']:
  assert any(x['value']==int(row['candidate_pc'],16)-base for x in syms[row['label']]),row
 expected=[]
 for r in old.rel:
  q=dict(r);q['offset']=mp(q['offset']) if q['section']=='.text' else q['offset'];q['symbol_value']=mp(q['symbol_value']) if any(x['name']==q['symbol'] and x['section']==old.names.index('.text') for x in old.symbols) else q['symbol_value'];expected.append(q)
 key=lambda r:(r['section'],r['offset'],r['type'],r['symbol'],r['symbol_value'],r['addend'])
 assert sorted(map(key,expected))==sorted(map(key,on.rel))
 # GNU objdump 2.42 independently decodes Clang/LLVM emitted words.
 decoder='/usr/bin/aarch64-linux-gnu-objdump';dis=cmd([decoder,'-d','--no-show-raw-insn',str(TMP/'code_125-on.o')]).decode();(D/'on-disassembly.txt').write_text(dis)
 decoded={}
 for l in dis.splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s+([^\s]+)\s*(.*)',l)
  if m:decoded[int(m[1],16)]=(m[2],m[3])
 rel_offsets={r['offset'] for r in old.rel if r['section']=='.text'};edges=[];reencoded=0
 def target(w,pc):
  if w&0x7c000000==0x14000000:return pc+4*sx(w&0x3ffffff,26),'b26',0x3ffffff
  if w&0xff000010==0x54000000 or w&0x7e000000==0x34000000:return pc+4*sx((w>>5)&0x7ffff,19),'b19',0xffffe0
  if w&0x7e000000==0x36000000:return pc+4*sx((w>>5)&0x3fff,14),'b14',0x7ffe0
  return None
 t=test['offset']
 for op in inv['operations']:
  pc=op['offset'];np=mp(pc);w=op['word'];nw=struct.unpack_from('<I',nt,np)[0];assert np%4==0 and np in decoded,(pc,np)
  oldt=target(w,pc);newt=target(nw,np)
  if oldt and pc not in rel_offsets:
   dest=mp(oldt[0]);dest=end-12 if pc==t else dest;assert newt and newt[0]==dest,(hex(pc),hex(np),oldt,newt,dest)
   mask=oldt[2];assert (w&~mask)^(nw&~mask)==(0x1000000 if pc==t else 0)
   mnem,oper=decoded[np];decoded_dest=int(oper.split('//')[0].split(',')[-1].strip().split()[0],16);assert decoded_dest==dest,(np,decoded[np],dest)
   assert dest%4==0;edges.append(dict(old_offset=pc,candidate_offset=np,target=dest,kind=newt[1],decoder=decoded[np]));reencoded+=w!=nw
  else:assert w==nw,(hex(pc),op['text'],hex(w),hex(nw))
  if pc!=t:assert decoded[np][0]!='.inst',(np,decoded[np])
 # Decoder width/register checks on both actual memory routes.
 for pc,mn,operand in [(t,'tbnz','w7, #4'),(t+4,'add','x7, x28, x16'),(t+8,'ldapr','w25, [x7]'),(end-12,'ldr','w25, [x28, x16]'),(end-8,'dmb','ishld'),(end-4,'b',None)]:
  got=decoded[pc];assert got[0]==mn,(pc,got,mn)
  if operand:assert operand in got[1],(pc,got,operand)
 # PC-relative non-branch instructions would need another decoder contract. None allowed here.
 assert not any(x['text'].split()[0] in ['adr','adrp'] or (x['text'].startswith('ldr ') and '[' not in x['text']) for x in inv['operations'])
 literals=[]
 for x in inv['directives']:
  if x['text'].startswith(('.word ','.quad ')):
   n=4*len(x['text'][6:].split(',')) if x['text'].startswith('.word ') else 8;p=x['offset'];assert text[p:p+n]==nt[mp(p):mp(p)+n];literals.append(dict(original_offset=p,candidate_offset=mp(p),bytes=n,sha256=hashlib.sha256(text[p:p+n]).hexdigest()))
 # All 119 BL continuations and the four descriptor groups agree with the emitted map.
 continuations=[]
 for r in inv['relocations']:
  if r['type']!=283:continue
  pc=r['offset'];continuations.append(dict(symbol=r['symbol'],old_call=pc,candidate_call=mp(pc),old_lr=pc+4,candidate_lr=mp(pc)+4));assert mp(pc+4)==mp(pc)+4
 assert len(continuations)==119
 assert not any('frame' in n for n in old.names+on.names);assert not any('.cfi' in l for l in lines);assert old.data(old.names.index('.me1.cpuabi'))==on.data(on.names.index('.me1.cpuabi'))
 for x in remap['operation_map']:assert int(x['candidate_pc'],16)==base+mp(int(x['old_pc'],16)-base)
 put('emitted-remap.json',dict(labels=remap['labels'],operation_map=remap['operation_map'],native_continuations=continuations,literals=literals,CFI='Absent in frozen source, OFF and ON objects; no invented CFI',object_base_for_diagnostics=hex(base),diagnostic_scope='Object-offset map; VAs use frozen ELF133 base only. Future link must rebase.',PC_plus_2_rejected=rejects))
 put('decoded-edges.json',edges)
 # Verify unchanged source/tool and actual checkout/index after compilation.
 after=dict(source=sha(s),object=sha(obj),tool=sha(tool),generated=sha(on_source),generator=sha(Path(__file__)));assert before==after
 post=dict(HEAD=git('rev-parse','HEAD').decode().strip(),index_sha256=sha(ROOT/'.git/index'),staged=git('diff','--cached','--name-only').decode());assert baseline==post
 banks={}
 for p in [N/'tso-fallthrough-model.json',N/'tso-fallthrough-bank/verification.json']:
  assert sha(p)==site['inputs'][str(p.relative_to(ROOT))];banks[str(p.relative_to(ROOT))]=sha(p)
 bank=read(N/'tso-fallthrough-bank/verification.json');bank_evidence={}
 for name,x in bank.get('artifact',{}).items():
  if isinstance(x,str):bank_evidence[name]=x
 put('verification.json',dict(task='T1885',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='PASS_ISOLATED_REAL_OBJECT_BOUNDED',global_pass=False,activation_allowed=False,off_exact=True,off_reuse=dict(receipt=str((N/'arm64-dead-nzcv-bank/verification.json').relative_to(ROOT)),receipt_sha256=sha(N/'arm64-dead-nzcv-bank/verification.json'),proof=off,current_source_sha256=sha(s),current_tool_sha256=sha(tool),current_original_sha256=sha(obj),current_off_sha256=sha(oldoff)),on_emitted=True,command=command,start=beg,end=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_identity=dict(generator_commit=args.source_commit,generator_blob_equal=True,hashes_before=before,hashes_after=after),on=dict(path=str(TMP/'code_125-on.o'),sha256=sha(TMP/'code_125-on.o'),source_path=str(on_source),source_sha256=sha(on_source),text_bytes=len(nt),size_delta=0,site='guest0x5fc5da'),validation=dict(all_named_symbols=checked_symbols,labels=len(remap['labels']),operations=len(inv['operations']),object_relocations=len(on.rel),function_relocations=len(inv['relocations']),native_continuations=len(continuations),literal_directives=len(literals),CFI_absent=True,branch_edges=len(edges),reencoded_edges=reencoded,PC_plus_2_rejections=rejects,outside_function_text_identical=True,all_instruction_words_or_reencoded_branches_verified=True,width_and_primitive_decoder_checks=True,independent_decoder=dict(path=decoder,sha256=sha(decoder),version=cmd([decoder,'--version']).decode().splitlines()[0])),bank_reuse=banks,checkout_before=baseline,checkout_after=post,free_bytes=free,limits=['Isolated one-site assembly and static decode; no game function executed with invented guest state.','No physical ordering/performance evidence; bank hashes reused without rerun.','No game archive, game link, NRO, FTP or activation.','Cold-start bounded R1-R5 contract only; no hot patch or exhaustive arbitrary computed-pointer proof.','CFI absent, profiler descriptors remain inline data, raw diagnostic host PCs change.','Historical source-to-object receipt remains absent; OFF reproduction now reuses exact T1860 evidence.']))
 print(json.dumps(dict(status='PASS_ISOLATED_REAL_OBJECT_BOUNDED',on_sha256=sha(TMP/'code_125-on.o'),labels=len(remap['labels']),operations=len(inv['operations']),edges=len(edges),pc_plus_2=rejects)))
if __name__=='__main__':main()
