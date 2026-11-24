#!/usr/bin/env python3
"""Independently close every unfenced plain access from the CFG corpus audit.
The only allowed remainder is a flags-byte store through the freshly returned
per-owner context pointer; the suffix must be an exact straight-line sequence.
"""
from pathlib import Path
import re,json,sys,hashlib
r=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]);audit=json.loads(Path(sys.argv[2]).read_text());out=Path(sys.argv[3])
rows=[];cache={}
for file in audit['rows']:
 for site in file['sites']:
  missing=[x for x in site['arm'] if not x['ordered']]
  if not missing:continue
  name=site['file']
  if name not in cache:cache[name]=(root/name).read_text()
  text=cache[name]
  a=re.search(r'^\s*// '+site['guest_pc']+r':[^\n]*',text,re.M);assert a
  n=re.search(r'^\s*// 0x',text[a.end():],re.M);assert n
  block=text[a.start():a.end()+n.start()]
  helper='    bl _recomp_guest_context_v2\n'
  assert block.count(helper)==1,site
  suffix=block.split(helper)[1]
  lines=[x.strip() for x in suffix.splitlines() if x.strip()]
  assert lines[:2]==['mov x6, x16','ldp x16, x30, [sp], #16'],(site,lines)
  # Ordered guest stores may follow (INC/DEC). Only the contiguous context prefix is excluded.
  assert len(lines)>=2+len(missing),(site,lines)
  lines=lines[:2+len(missing)]
  for line in lines[2:]:assert re.fullmatch(r'strb w[0-9]+, \[x6, #0x9[cd]\]',line),(site,line)
  assert [x['arm'] for x in missing]==lines[2:]
  rows.append(dict(file=name,function=site['function'],guest_pc=site['guest_pc'],guest=site['guest'],stores=lines[2:],proof=block))
asm=(r/'runtime/bare/guest_context.S').read_text();c=(r/'runtime/bare/guest_context.c').read_text();h=(r/'runtime/bare/guest_context.h').read_text()
assert 'tprel_hi12:lift_host_active_context_v2' in asm and 'tprel_hi12:lift_host_main_context_v2' in asm
assert '#define CONTEXT_TLS _Thread_local' in c
assert 'pf' in h and 'af' in h
result=dict(status='PASS',unfenced_plain_stores=sum(len(x['stores']) for x in rows),guest_comment_sites=len(rows),unresolved=[],scope='Exact suffix after context helper; helper uses per-owner TLS, not guest arena',helper_sha256=hashlib.sha256(asm.encode()).hexdigest(),proofs=rows)
assert result['unfenced_plain_stores']==audit['counts']['unordered_arm_sites']
out.write_text(json.dumps(result,indent=2)+'\n');print('FLAGS_CONTEXT_PASS',result['unfenced_plain_stores'],'stores,',len(rows),'sites, no unresolved guest stores')
