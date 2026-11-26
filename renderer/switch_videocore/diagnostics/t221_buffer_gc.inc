// SPDX-License-Identifier: GPL-2.0-or-later
// Enter only on a drained CP with all admitted CPU producers stopped. Callback
// pins are checked AGAIN after draining; regular GC/OnSubmit cannot enter here.
if(T221::requested) {
    const auto collect=[&]() -> u64 {
    const auto wanted=T221::wanted;
    if(!liverpool->IsOnGpuThread() || !lift_gc_exclusive() || !dirty_scanner) return 0;
    if(!wanted && total_used_memory<trigger_gc_memory) return 0;
    const u64 last_use=scheduler.CurrentTick();
    scheduler.Finish();
    scheduler.PopPendingOperations();
    if(!lift_gc_exclusive() || scheduler.GetMasterSemaphore()->KnownGpuTick()<last_use) return 0;
    auto found=T221::caches.find(this);if(found==T221::caches.end()) return 0;
    std::vector<std::pair<BufferId,T221::Stamp>> selected;
    unsigned scanned=0;
    lru_cache.ForEachItemBelow(gc_tick,[&](BufferId id)->bool {
        if(++scanned>128 || selected.size()==32)return true;
        const auto it=found->second.live.find(id.index);
        if(it!=found->second.live.end())selected.emplace_back(id,it->second);
        return false;
    });
    u64 retired=0;
    for(const auto& [id,stamp]:selected) {
        const auto it=found->second.live.find(id.index);
        if(it==found->second.live.end() || it->second.nonce!=stamp.nonce)continue;
        if(!stamp.mapping || lift_gc_mapping_generation(stamp.address,stamp.size)!=stamp.mapping)continue;
        Buffer& buffer=slot_buffers[id];
        if(buffer.is_deleted || buffer.is_picked || buffer.CpuAddr()!=stamp.address || buffer.SizeBytes()!=stamp.size)continue;
        if(IsRegionGpuModified(stamp.address,stamp.size) || texture_cache.HasGpuModifiedImageInRegion(stamp.address,stamp.size))continue;
        // Force a fresh CPU scan even within the same frame. A clean candidate
        // has neither GPU-authoritative contents nor any unpublished CPU change.
        dirty_scanner->NotifyExternalChange();
        dirty_scanner->Scan(stamp.address,stamp.size);
        if(IsRegionCpuModified(stamp.address,stamp.size) || !lift_gc_exclusive())continue;
        // Logical invalidation forces a future allocation to reload guest bytes,
        // even when the dirty scanner would otherwise see an unchanged hash.
        memory_tracker->MarkRegionAsCpuModified(stamp.address,stamp.size);
        dirty_scanner->OnUnmap(stamp.address,stamp.size);
        DeleteBuffer(id);
        retired+=stamp.size;
        if(wanted && retired>=wanted)break;
    }
    // Submit BDA removals and the retirement tick, then actually run destructors.
    // retired is logical accounting ONLY; VMA/vkFreeMemory receipts are separate.
    if(retired){scheduler.Finish();scheduler.PopPendingOperations();}
    return retired;
    };
    T221::last_retired=collect();
    return;
}
