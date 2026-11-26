from pathlib import Path
import subprocess,tempfile,re
r=Path(__file__).resolve().parents[2]; source=(r/'renderer/switch_videocore/nro32/src/video_core/buffer_cache/buffer_cache.cpp').read_text(); snippets=source.split('std::pair<Buffer*, u32> BufferCache::ObtainBufferForImage(')[1:];assert len(snippets)==2
for snippet in snippets:
 pre=snippet.split('// Check if any buffer',1)[0]
 assert 'if (!T351::NeedsStaging(offset,instance.StorageMinAlignment())) return ObtainBuffer(gpu_addr,size,false,false);' in pre
 assert 'ASSERT_MSG(size <= StagingBufferSize,"unaligned image exceeds staging buffer")' in pre
 assert 'T400::RecordImageFinish(tracker_modified,ranges_modified)' in pre
for fragment in source.split('void BufferCache::SynchronizeBuffersInRange(')[1:]:assert 'gpu_modified_ranges.Add(start, size)' not in fragment.split('void BufferCache::WriteDataBuffer',1)[0]
sample=(r/'renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp').read_text(); assert 'record("t407_counts",t407)' in sample
for field in ['finish_tracker','finish_ranges','finish_both','imported_hit','imported_bytes','stream_hit','stream_bytes','staging_hit','staging_bytes']: assert field+'=' in sample
code=r"""
#include "t351_host_import_plan.h"
#include "t400_metrics.h"
#include <cassert>
int main(){
 assert(!T351::NeedsStaging(16,16));assert(T351::NeedsStaging(17,16));
 T400::RecordImageFinish(1,0);T400::RecordImageFinish(0,1);T400::RecordImageFinish(1,1);T400::RecordImageFinish(0,0);
 assert(T400::finish_tracker==1 && T400::finish_ranges==1 && T400::finish_both==1);
}
"""
with tempfile.TemporaryDirectory() as t:
 f=Path(t)/'test.cpp';f.write_text(code);exe=Path(t)/'test';subprocess.run(['g++','-std=c++20','-pthread','-I'+str(r/'renderer/switch_videocore/diagnostics'),str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('PASS image alignment, oversized guard and finish categories')
