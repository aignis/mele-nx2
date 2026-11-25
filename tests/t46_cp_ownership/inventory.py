#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Inventory the supported f952 CP writer paths, not arbitrary future PM4 forms.
from pathlib import Path
import sys,json,hashlib
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();assert root.is_relative_to(Path('/home/icasula')) and out.is_relative_to(Path('/home/icasula'))
files={name:root/path for name,path in {'liverpool':'src/video_core/amdgpu/liverpool.cpp','packets':'include/video_core/amdgpu/pm4_cmds.h','buffers':'src/video_core/buffer_cache/buffer_cache.cpp','textures':'src/video_core/texture_cache/texture_cache.cpp'}.items()}
texts={k:p.read_text() for k,p in files.items()}
routes={'liverpool':['occlusion','eos','eop','eos-gds','ce-dump','gfx-write-data','asc-write-data','asc-read-pointer'],'packets':['release32','release64','release-clock','release-perf','semaphore-increment','semaphore-write','semaphore-consume'],'buffers':['host-fill','host-copy']}
covered=[]
for unit,names in routes.items():
 for name in names:
  count=texts[unit].count('"'+name+'"');assert count==2,(unit,name,count)
  covered.append(dict(route=name,source=str(files[unit]),switch_and_pc_sites=count))
for raw in ['*Address<u32*>() =','*Address<u64*>() =','*Address<u64*>() -=']:
 assert raw not in texts['packets'],raw
assert 'while (!mem_semaphore->Signaled())' not in texts['liverpool']
assert texts['liverpool'].count('rasterizer->GetBufferCache().ReadMemory(dst,num_dwords*sizeof(u32));')==2
assert 'scheduler.DeferOperation(write_data)' not in texts['buffers']
assert texts['textures'].count('sync = true; // No pending guest copy')==2
callbacks=[
 dict(source='buffer_cache/buffer_cache.cpp',kind='Guest writeback',status='T37 reservation and synchronous retirement; both entry points covered by T37 controls.'),
 dict(source='texture_cache/texture_cache.cpp',kind='Guest image writeback',status='T37 reservation, sync forced true. Legacy priority branch unreachable; no new callback introduced.'),
 dict(source='buffer_cache/fault_manager.cpp',kind='Deferred GPU fault handling',status='FindBuffer/cache registration and BDA GPU-table updates; no guest label/result store.'),
 dict(source='buffer_cache/buffer_cache.cpp; texture_cache/texture_cache.cpp',kind='Deferred slot/temporary-buffer/image destruction',status='Resource lifetime only, no guest destination.'),
 dict(source='texture_cache/tile_manager.cpp; texture_cache/blit_helper.cpp',kind='Deferred VMA/view destruction',status='Host/GPU resource cleanup only.'),
 dict(source='renderer_vulkan/vk_presenter.cpp',kind='Deferred screenshot saving',status='SavePendingScreenshots writes host files, not guest memory.'),
 dict(source='core/platform.h: IrqController::Signal',kind='IRQ handlers',status='Invoked synchronously after label store and reservation release; handlers can acquire their own lease. External handler guest writes are outside video_core and are not certified here.')]
result=dict(base='93cc3eb6',routes=covered,original_1686_map=dict(policy_marking_packets=160,guest_writing_packets=70,nonwriting_events=90,internal_first_cp_readers=55,external_or_unknown_guest_first_readers=15,covered=['12 occlusion dumps','48 EOS','10 EOP']),callbacks=callbacks,unsupported=['COPY_DATA remains upstream warning/unimplemented; no writer invented.','Unsupported DataSelect/command/address forms retain upstream rejection.'],source_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()},scope='All listed supported CP guest writes use normalized reservation keys; no claim about runtime/HLE writers outside video_core.')
out.write_text(json.dumps(result,indent=2)+'\n');print('T46_ROUTES',len(covered))
