#!/usr/bin/env python3
"""Compose T221 over exact19 sources. Does not copy upstream/native alternatives.
Additional header methods do not change class layouts. No production enable by default.
"""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ['source','platform','upstream','output']:p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();r=Path(__file__).resolve().parents[1];d=r/'renderer/switch_videocore/diagnostics'
a.output.mkdir(parents=True,exist_ok=False);receipts=[]
def replace(s,old,new):
 assert s.count(old)==1,(old,s.count(old));return s.replace(old,new,1)
def write(rel,s,origin):
 q=a.output/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(s);receipts.append({'output':str(q),'sha256':hashlib.sha256(s.encode()).hexdigest(),'origin':str(origin),'origin_sha256':hashlib.sha256(origin.read_bytes()).hexdigest()})
f=a.source/'src/video_core/buffer_cache/buffer_cache.cpp';s=f.read_text();head,tail=s.split('#else',1)
assert hashlib.sha256(f.read_bytes()).hexdigest()=='a74cfa216c058b6e4f83c6712e643a8f11917b6a86404d3246a9509ec16a92fb'
head=replace(head,'#include "t196_buffer_diag.h"','#include "t196_buffer_diag.h"\n#include "t221_buffer_gc.h"')
head=replace(head,'BufferCache::~BufferCache() = default;','BufferCache::~BufferCache() { T221::caches.erase(this); }')
head=replace(head,'    auto& new_buffer = slot_buffers[new_buffer_id];','    auto& new_buffer = slot_buffers[new_buffer_id];\n    T221::Created(this,new_buffer_id.index,new_buffer.CpuAddr(),new_buffer.SizeBytes());')
head=replace(head,'void BufferCache::DeleteBuffer(BufferId buffer_id) {','void BufferCache::DeleteBuffer(BufferId buffer_id) {\n    T221::caches[this].live.erase(buffer_id.index);')
head=replace(head,'void BufferCache::RunGarbageCollector() {','void BufferCache::RunGarbageCollector() {\n'+(d/'t221_buffer_gc.inc').read_text())
write('src/video_core/buffer_cache/buffer_cache.cpp',head+'#else'+tail,f)
# Cover every call site of the actual priority scheduler queue. Its queued work
# owns a pin until callback destruction, including cancellation and exceptions.
for rel in ['video_core/texture_cache/texture_cache.cpp','video_core/renderer_vulkan/vk_presenter.cpp']:
 f=a.platform/'src'/rel
 if not f.exists():f=a.upstream/'src'/rel
 s=f.read_text();head,tail=s.split('#else',1) if s.startswith('#if defined(__SWITCH__)') else (s,'')
 count=head.count('.DeferPriorityOperation(');assert count,(rel,count)
 import re
 head=re.sub(r'(\w+)\.DeferPriorityOperation\(',r'T221::DeferPriority(\1,',head)
 head='#include "t221_async.h"\n'+head
 write('src/'+rel,head+('#else'+tail if tail else ''),f)
# Backend ABI: all CPU roots already parked by the caller, no guest context here.
f=r/'renderer/switch_videocore/abi/backend.cpp';s=f.read_text();s += """
#ifdef LIFT_T221_GC
#include "lift_gc_guard.h"
#include "t221_buffer_gc.h"
extern "C" int lift_vc_collect_clean() {
 if(!lift_gc_exclusive())return -EPERM;
 return invoke("collect_clean",[&]{
  auto& c=active();
  c.drain();
  // CP could have queued a priority callback while CPU roots were parking.
  // The pending-callback pin invalidates admission until that work completes.
  if(!lift_gc_exclusive())return;
  apply_invalidations(c);
  run_on_gpu(c,[&]{T221::Request request; c.rasterizer->GetBufferCache().RunGarbageCollector();});
 });
}
#endif
"""
write('abi/backend.cpp',s,f)
(a.output/'sources.json').write_text(json.dumps(receipts,indent=2))
print(json.dumps(receipts,indent=2))
