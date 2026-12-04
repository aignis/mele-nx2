"""T2892: structural counts from preserved exec,nochain trace, never a timing benchmark."""
import argparse,collections,gzip,hashlib,json,re,struct
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def analyze(root,out):
 elf=root/'qemu.elf'; raw=elf.read_bytes();assert sha(elf)=='e64866030db8bdcfc8301d12245446a45d3b28e3f6ff9e4878221c5d7c6b74b9'
 asm={}
 for l in (out/'disassembly.txt').read_text().splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\S+)\s*(.*)',l)
  if m:asm[int(m[1],16)]=(m[2],m[3])
 funcs=[]
 for l in (root/'qemu.nm').read_text().splitlines():
  p=l.split()
  if len(p)==4 and p[3]=='_Z9tree_stepP12GuestContext':start,size=int(p[0],16),int(p[1],16)
 end=start+size
 counts=collections.Counter();edges=collections.Counter();dispatch=collections.Counter();targets=collections.Counter();prev=None;pending=False;current=None;guest_edges=collections.Counter()
 # Resolve switch destinations directly from ELF PT_LOAD bytes, not source addresses guessed from TBs.
 phoff=struct.unpack_from('<Q',raw,32)[0];phsize,phnum=struct.unpack_from('<HH',raw,54)
 def readva(addr):
  for n in range(phnum):
   typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',raw,phoff+n*phsize)
   if typ==1 and va<=addr<va+fs:return struct.unpack_from('<H',raw,off+addr-va)[0]
  raise ValueError(hex(addr))
 source=(root/'inputs/tree.cpp').read_text();cases={int(m[1],16):m[2] for m in re.finditer(r'case 0x([0-9a-f]+)ULL:\{(.*?)(?=case 0x|default:)',source,re.S)}
 dest=collections.defaultdict(list)
 for pc in cases:
  if 0xe90700<=pc<=0xe9083c:table,base,lo=0x45bf30,0x400838,0xe90700
  elif 0x1753e10<=pc<=0x1753e56:table,base,lo=0x45c1aa,0x400898,0x1753e10
  elif 0x771910<=pc<=0x771a7b:table,base,lo=0x45bc58,0x400860,0x771910
  else:raise ValueError(hex(pc))
  dest[base+4*readva(table+2*(pc-lo))].append(pc)
 with gzip.open(root/'qemu-exec-complete.log.gz','rt') as f:
  for l in f:
   m=re.search(r'\[[^/]+/([0-9a-fA-F]+)/',l)
   if not m:continue
   pc=int(m[1],16);counts[pc]+=1
   if prev is not None and start<=prev<end:edges[prev,pc]+=1
   if pending:
    targets[pc]+=1
    mapped=dest.get(pc,[]);nxt=mapped[0] if len(mapped)==1 else None
    if current is not None and nxt is not None:guest_edges[current,nxt]+=1
    current=nxt;pending=False
   # dispatch BRs each end their TB; identify whether current TB includes one below
   if start<=pc<end:
    a=pc
    while a in asm:
     op,args=asm[a]
     if op=='br' and a in (0x400834,0x40085c,0x400894):dispatch[a]+=1;pending=True
     if op.startswith('b.') or op in ('b','bl','blr','br','ret','cbz','cbnz','tbz','tbnz') or (a+4)//4096!=a//4096:break
     a+=4
   prev=pc
 weighted=collections.Counter();static=collections.Counter();blocks=[]
 for pc,n in counts.items():
  if not start<=pc<end:continue
  a=pc;seq=[]
  while a in asm:
   op,args=asm[a];seq.append(a);weighted['instructions']+=n
   if re.search(r'\[x0(?:,|\])',args) and (op.startswith(('ld','st'))):weighted['context_memory_instructions_x0']+=n;static[hex(a)+' '+op+' '+args]+=n
   if a==0x4007fc:weighted['rip_load']+=n
   if a==0x402bf0:weighted['common_rip_store']+=n
   if a<0x400838 or 0x400848<=a<0x400860 or 0x40086c<=a<0x400898:weighted['dispatch_prefix_instructions']+=n
   if op=='ret':weighted['returns']+=n
   if op.startswith('b.') or op in ('b','bl','blr','br','ret','cbz','cbnz','tbz','tbnz') or (a+4)//4096!=a//4096:break
   a+=4
  blocks.append(dict(pc=hex(pc),hits=n,end=hex(a),instructions=len(seq)))
 straight=[]
 for (a,b),n in guest_edges.items():
  body=cases[a];ts=set(int(x,16) for x in re.findall(r'ctx->rip\s*=\s*0x([0-9a-f]+)ULL',body))
  # Conservative candidate: a single literal successor, no guest stack transport/call/return.
  if ts=={b} and 'ctx->rsp' not in body and 'if (' not in body:
   straight.append(dict(source=hex(a),target=hex(b),observed=n))
 mismatches=[]
 for (pc,nxt),n in edges.items():
  a=pc
  while a in asm:
   op,args=asm[a]
   if op.startswith('b.') or op in ('b','bl','blr','br','ret','cbz','cbnz','tbz','tbnz') or (a+4)//4096!=a//4096:break
   a+=4
  targets_=re.findall(r'(?<![a-z0-9])([0-9a-f]{6,})\s*<',args)
  allowed=None
  if op in ('b','bl'):allowed={int(targets_[0],16)}
  elif op.startswith('b.') or op in ('cbz','cbnz','tbz','tbnz'):allowed={a+4,int(targets_[0],16)}
  elif op not in ('br','blr','ret'):allowed={a+4}
  if allowed is not None and nxt not in allowed:mismatches.append(dict(pc=hex(pc),end=hex(a),next=hex(nxt),hits=n))
 assert not mismatches,mismatches
 assert sum(counts.values())==1891741
 assert counts[start]==120129 and sum(dispatch.values())==120128
 assert sum(targets.values())==sum(dispatch.values())
 assert weighted['returns']==120128
 result=dict(tb_successor_validation_mismatches=mismatches,task='T2892',elf_sha256=sha(elf),trace_sha256=sha(root/'qemu-exec-complete.log.gz'),disassembly_sha256=sha(out/'disassembly.txt'),tree_start=hex(start),tree_size=size,trace_records=sum(counts.values()),tree_tb_records=sum(n for pc,n in counts.items() if start<=pc<end),tree_entry_hits=counts[start],dispatch_br_hits={hex(k):v for k,v in dispatch.items()},dispatch_target_hits={hex(k):dict(hits=v,guest_candidates=[hex(x) for x in dest.get(k,[])]) for k,v in targets.items()},reconstructed=weighted,context_sites=static,host_blocks=blocks,guest_transition_observations=sum(guest_edges.values()),conservative_straight_edge_candidates=straight,estimated_dispatch_roundtrips_avoidable=sum(x['observed'] for x in straight),method=['Trace target PC is second bracket slash field. Exact entry and TB/BR counts from existing exec,nochain stream.','Instruction and x0 memory counts reconstructed by scanning disassembly from each TB start through first AArch64 control transfer or page boundary; not a new instruction trace. x0 is context in normal tree path; failure path excluded from context total claim.','Dispatch tables read from ELF PT_LOAD; map destination to unique emitted source case. Track consecutive dispatches across the caller loop; ambiguous destinations excluded. Candidate filtering excludes guest stack/call/return transport and requires literal successor equality.','Avoidable roundtrips is structural estimate only for observed adjacent uniquely mapped cases with single literal successor, no rsp use and no conditional. Each could eliminate one tree return/caller loop/entry/dispatch; quota, coverage, failure semantics must be preserved.','No cycle, wall-time, speedup or full-corpus claim. Context memory instructions count instructions, not bytes or bus transactions.'])
 out.joinpath('counts.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k not in ('context_sites','host_blocks','dispatch_target_hits','conservative_straight_edge_candidates','method')})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();analyze(a.root,a.out)
