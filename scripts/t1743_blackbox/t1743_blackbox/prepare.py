"""Diagnostic-only transforms of effective 133 committed snapshots."""
from pathlib import Path
import json,re,difflib
R=Path.cwd();S=R/'scripts/t1743_blackbox';G=S/'generated';G.mkdir(exist_ok=True);B=json.loads((R/'scripts/t1749/inputs.json').read_text());changes={};diff=[]
def guard(s,needle):
 assert s.count(needle)==1,needle
 return s.replace(needle,needle+'\n if(!RendererLabBlackbox::Recording())return;')
for src,f in B['files'].items():
 if not f['project']:continue
 gp=f['git_path'];p=R/gp;name=p.name;data=p.read_bytes();s=data.decode();original=s
 if name=='blackbox116.h':
  s='#include "renderer_lab_state.h"\n'+s
  for needle in [' void Publish(T& value) {','inline void Observed(uint64_t tick,uint64_t source) {','inline void EventFor(uint64_t action,Resource r,uint64_t tick=0,uint64_t done=0) {','inline void Life(uint64_t action,uint64_t kind,uint64_t h,uint64_t offset=0,uint64_t size=0,uint64_t tick=0,uint64_t done=0) {']:s=guard(s,needle)
  # Create, Address, Lookup, Use, Start, Write/Persist/Dump stay untouched.
 elif name=='capture116.h':s=guard(s,' vk::Buffer args={},uint64_t base=0,uint64_t argsize=0,bool direct_addresses=false) {')
 elif name=='render116.h':s=guard(s,'inline void Rendering(const vk::RenderingInfo& info) {')
 elif name=='commands116.h':
  # Keep cb statements outside the recording branches, precisely once.
  for line in s.splitlines(True):
   t=line.strip()
   if 'RecordCommand(' in t and not t.startswith('template'):
    if 'cb.' in line:
     pos=line.index('cb.');diag=line[:pos];call=line[pos:];s=s.replace(line,'  if(RendererLabBlackbox::Recording()) { '+diag.strip()+' } '+call)
    else:s=s.replace(line,'  if(RendererLabBlackbox::Recording()) { '+t+' }\n')
   elif t.startswith('auto sr=Lookup('):s=s.replace(line,'  if(RendererLabBlackbox::Recording()) { '+t+'\n')
  s=s.replace('  if(RendererLabBlackbox::Recording()) { for(const auto& r:regions)RecordCommand(1,1,Id(s),1,Id(d),r,Bounds(r.srcOffset,r.size,sr)|Bounds(r.dstOffset,r.size,dr)); }','  for(const auto& r:regions)RecordCommand(1,1,Id(s),1,Id(d),r,Bounds(r.srcOffset,r.size,sr)|Bounds(r.dstOffset,r.size,dr));')
  s=guard(s,'template<class P> void RecordCommand(uint64_t op,uint64_t sk,uint64_t sh,uint64_t dk,uint64_t dh,const P& p,uint64_t flags=0) {')
  # copyBuffer opens before Lookup and needs one enclosing brace before cb.
  s=s.replace('  cb.copyBuffer(s,d,regions);','  }\n  cb.copyBuffer(s,d,regions);')
  # fillBuffer Lookup belongs inside branch (line preceding packing/forwarding).
  s=s.replace('  auto r=Lookup(1,Id(d));uint64_t n=size==VK_WHOLE_SIZE && offset<=r.size ? r.size-offset:size;\n','')
  s=s.replace('if(RendererLabBlackbox::Recording()) { std::array<uint64_t,3>','if(RendererLabBlackbox::Recording()) { auto r=Lookup(1,Id(d));uint64_t n=size==VK_WHOLE_SIZE && offset<=r.size ? r.size-offset:size; std::array<uint64_t,3>')
 elif name.endswith('.cpp'):
  # Do not gate registry identity updates. Only pure recording calls selected.
  s=re.sub(r'Blackbox116::(?:Capture|Rendering|Life|Observed)\(',lambda m:'if(RendererLabBlackbox::Recording()) '+m.group(),s)
  if name=='backend.cpp':
   old='c.gpu->WaitGpuIdle();\n  output_buffer(c,index,"present",true);';assert s.count(old)==1;s=s.replace(old,'c.gpu->WaitGpuIdle();\n  RendererLabBlackbox::ApplyAtIdleBoundary();\n  output_buffer(c,index,"present",true);');s='#include "renderer_lab_impl.h"\n'+s
 if s==original:continue
 dest=G/p.parent.name/name;dest.parent.mkdir(exist_ok=True);dest.write_bytes(s.encode());changes[src]=dest.relative_to(R).as_posix();diff.extend(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile=gp,tofile=dest.relative_to(R).as_posix()))
(G/'.gitattributes').write_text('* -text\n');(S/'changes.json').write_text(json.dumps(changes,indent=2));(S/'blackbox.patch').write_text(''.join(diff));print('changed snapshots',len(changes))
