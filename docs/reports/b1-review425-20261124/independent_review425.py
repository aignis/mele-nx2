#!/usr/bin/env python3
"""Audit authoritative, copied assembly; never writes source/object inputs.
Unit: guest comment site vs emitted ARM memory instruction, reported separately.
Non-frame is conservative: no MOV RBP,RSP, another explicit RBP write, or access
before establishment. POP RBP / LEAVE are accepted epilogue restores only.
"""
import re,json,sys,time,hashlib,bisect
from pathlib import Path
from collections import Counter
FN=re.compile(r'^_fn_(0x[0-9a-f]+):\s*$',re.M)
COMMENT=re.compile(r'^\s*// (0x[0-9a-f]+): ([^\n]+)$',re.M)
MEM=re.compile(r'\[[^\]\n]*\b(?:RBP|EBP)\b[^\]\n]*\]')
PLAIN=re.compile(r'^\s*((?:ldr|str|ldur|stur|ldp|stp|ldnp|stnp|ld[1-4]r?|st[1-4]|ldxr|stxr|ldxp|stxp)\w*)\s+([^\n]*\[x\d+(?:,|\])[^\n]*)$',re.M)
PREFIX=re.compile(r'^(?:(?:Prefix\([^)]*\)|LOCK|REP\w*)\s+)+')
def canonical(ins):return PREFIX.sub('',ins.strip())
READONLY={'CMP','TEST','PUSH','CALL','JMP','BT','PREFETCHT0','PREFETCHT1','PREFETCHT2','PREFETCHNTA','NOP'}
def frame_states(comments,body):
 # Finite CFG proof: a frame must be established on EVERY path to an access.
 # Track both entry states independently, so conditional epilogues are not
 # confused with reassignment of a still-live frame in a later layout block.
 from collections import deque
 bypc={c[1]:i for i,c in enumerate(comments)};states=[set() for _ in comments]
 if not comments:return states
 entries={0}
 for j,c in enumerate(comments):
  start=comments[j-1].end() if j else 0
  if re.search(r'^L_fn_0x[0-9a-f]+_loc_0x[0-9a-f]+:',body[start:c.start()],re.M):entries.add(j)
 for j in entries:states[j].add(False)
 work=deque((j,False) for j in sorted(entries))
 while work:
  i,frame=work.popleft();c=comments[i];ins=canonical(c[2]);op=ins.split()[0]
  if ins=='MOV RBP, RSP':frame=True
  elif ins=='POP RBP' or op=='LEAVE':frame=False
  end=comments[i+1].start() if i+1<len(comments) else len(body)
  targets=re.findall(r'\b(?:b(?:\.[a-z]+)?|cbn?z|tbn?z)\s+[^\n]*?L_fn_0x[0-9a-f]+_loc_(0x[0-9a-f]+)',body[c.end():end])
  successors=[]
  if op.startswith('J') or op.startswith('LOOP'):
   successors.extend(bypc[x] for x in targets if x in bypc)
  if op not in ('JMP','RET','RETF','UD2','HLT') and i+1<len(comments):successors.append(i+1)
  for j in successors:
   if frame not in states[j]:states[j].add(frame);work.append((j,frame))
 return states

def audit(path,cfg=False):
 text=path.read_text(); line_starts=[0]+[m.end() for m in re.finditer('\n',text)]; matches=list(FN.finditer(text));counts=Counter();funcs=[];sites=[]
 for n,m in enumerate(matches):
  body=text[m.end():matches[n+1].start() if n+1<len(matches) else len(text)]
  counts['functions']+=1
  # Fast reject: frame-free accesses are a tiny subset. No per-line full-file parse.
  if not MEM.search(body):continue
  comments=list(COMMENT.finditer(body));frame=[];other=[];restores=[]
  for c in comments:
   ins=canonical(c[2]);op,_,args=ins.partition(' ');ops=[x.strip() for x in args.split(',')]
   if ins=='MOV RBP, RSP':frame.append(c.start());continue
   if ins=='POP RBP' or op=='LEAVE':restores.append(c.start());continue
   if op not in READONLY and (ops[0] in ('RBP','EBP','BP','BPB') or (op=='XCHG' and any(x in ('RBP','EBP','BP','BPB') for x in ops))):other.append(dict(address=c[1],instruction=ins))
  cat='reassigned' if frame and other else 'written' if other else 'inherited' if not frame else 'pure_frame'
  proven=frame_states(comments,body) if cfg and cat=='pure_frame' else None
  selected=[]
  for j,c in enumerate(comments):
   if not MEM.search(c[2]):continue
   end=comments[j+1].start() if j+1<len(comments) else len(body)
   lowered=body[c.end():end];accesses=[]
   for am in PLAIN.finditer(lowered):
    op=am[1];tail=lowered[am.end():];head=lowered[:am.start()]
    # Existing adjacent fences protect crossing-boundary fallback accesses.
    protected=bool(re.match(r'\s*dmb\s+ish(?:ld)?\b',tail)) if op.startswith('ld') else bool(re.search(r'dmb\s+ish\s*$',head))
    accesses.append(dict(arm=am[0].strip(),ordered=protected,kind='vector' if re.match(r'\s*[bhsdqv]\d',am[2]) else 'gpr'))
   un=[a for a in accesses if not a['ordered']]
   localcat='unproven_cfg' if cat=='pure_frame' and ((cfg and proven[j]!={True}) or c.start()<frame[0]) else cat
   # Address-only LEA has no guest memory instruction and is excluded.
   if not accesses:continue
   counts['all_rbp_guest_sites']+=1;counts['all_rbp_arm_plain']+=len(un)
   if localcat=='pure_frame':continue
   row=dict(rbp_base=bool(re.search(r'\[(?:RBP|EBP)(?:[+\-\]])',c[2])),file=path.name,function=m[1],guest_pc=c[1],guest=c[2],category=localcat,arm=accesses,
            source_line=bisect.bisect_right(line_starts,m.end()+c.start()))
   sites.append(row);selected.append(row)
   counts[localcat+'_guest_sites']+=1;counts['nonframe_guest_sites']+=1
   for a in un:counts['unordered_'+a['kind']]+=1;counts['unordered_arm_sites']+=1
  if selected:
   funcs.append(dict(function=m[1],category=cat,frame_assignments=len(frame),other_writes=other,sites=len(selected)))
 counts['nonframe_functions']=len(funcs)
 return dict(file=path.name,counts=dict(counts),functions=funcs,sites=sites)
def main():
 root=Path(sys.argv[1]);dest=Path(sys.argv[2]);start=time.monotonic();rows=[audit(f,'--cfg' in sys.argv[3:]) for f in sorted(root.glob('*.s'))];total=Counter()
 for r in rows:total.update(r['counts'])
 result=dict(cfg='--cfg' in sys.argv[3:],files=len(rows),counts=dict(total),affected_files=[r['file'] for r in rows if r['sites']],seconds=time.monotonic()-start,rows=rows)
 sites=[s for r in rows for s in r['sites'] if any(not a['ordered'] for a in s['arm'])]
 result['unordered_summary']=dict(guest_sites=len(sites),functions=len({(s['file'],s['function']) for s in sites}),files=len({s['file'] for s in sites}))
 base=[s for s in sites if s['rbp_base']]
 result['unordered_rbp_base']=dict(guest_sites=len(base),functions=len({(s['file'],s['function']) for s in base}),files=len({s['file'] for s in base}),arm_sites=sum(not a['ordered'] for s in base for a in s['arm']))
 dest.write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
