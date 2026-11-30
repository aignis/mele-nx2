"""T1285 (snapshot de lecturas importadas): exact104 archive, no link/deploy.
Runs in WSL; conservative all-stage gate excludes consumers with any image,
DMA or special buffer. Historical writes remain excluded even after readback.
"""
import argparse,hashlib,json,subprocess,shutil,re
from pathlib import Path
BASE=Path('/home/icasula/e3-t964-graphics72-import/out/t964')
CONTROL=BASE/'libshadps4_videocore_sw2.a'
HASH='e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145'
PREFIX='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def once(s,a,b):
    assert s.count(a) in (1,2),(a,s.count(a))
    return s.replace(a,b)
def run(c,log=None,**kw):
    if log:
        with Path(log).open('w') as f:subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True,**kw)
    else:return subprocess.check_output(c,text=True,**kw)
def patch(member,s):
    if member=='backend.cpp.o':
        return '#include "t1285_snapshot.h"\n'+once(s,'  next->gpu=std::make_unique<AmdGpu::Liverpool>();','  T1285::Freeze("sdmc:/switch/me1-imported-snapshot.cfg");\n  next->gpu=std::make_unique<AmdGpu::Liverpool>();')
    if member=='src__video_core__buffer_cache__buffer.cpp.o':
        # Existing coalescing indexed the next unused watch. After wrap that
        # stale slot may match the tick and leave the new upper bound untracked.
        s=once(s,'current_watches[current_watch_cursor].','current_watches[current_watch_cursor - (T1285::enabled ? 1 : 0)].')
        s=once(s,'void StreamBuffer::Commit() {','''void StreamBuffer::Commit() { CommitTick(scheduler->CurrentTick()); }

void StreamBuffer::CommitSnapshot() { CommitTick(UINT64_MAX); }

void StreamBuffer::SealSnapshots(u64 tick) {
    ASSERT(tick!=UINT64_MAX);
    // Zero cancels only a preparation with no recorded consumer.
    for(size_t i=0;i<current_watch_cursor;++i)
        if(current_watches[i].tick==UINT64_MAX) current_watches[i].tick=tick;
    if(invalidation_mark) for(size_t i=0;i<*invalidation_mark;++i)
        if(previous_watches[i].tick==UINT64_MAX) previous_watches[i].tick=tick;
}

void StreamBuffer::CommitTick(u64 tick) {''')
        # Only the Commit body uses CurrentTick here. Keep normal Commit ABI.
        start=s.index('void StreamBuffer::CommitTick(');end=s.index('void StreamBuffer::ReserveWatches',start)
        s=s[:start]+s[start:end].replace('scheduler->CurrentTick()','tick')+s[end:]
        s=once(s,'        auto& watch = previous_watches[wait_cursor];','''        auto& watch = previous_watches[wait_cursor];
        if (watch.tick==UINT64_MAX) return false; // unresolved reservation; never wait/recycle''')
        s=once(s,'    if (offset + size > this->size_bytes) {','''    if (offset + size > this->size_bytes) {
        // A rejected or cancelled partial generation must not discard older
        // live watches when another request wraps for a second time.
        if (T1285::enabled && !WaitPendingOperations(this->size_bytes,allow_wait))
            return {nullptr,0};''')
        return '#include "t1285_snapshot.h"\n'+s
    if 'buffer_cache.cpp' in member:
        s=s.replace('static std::unordered_map<const BufferCache*,BufferId> imported_ids;', 'static std::unordered_map<const BufferCache*,BufferId> imported_ids;\nstatic std::unordered_map<const BufferCache*,std::unique_ptr<StreamBuffer>> snapshot_pools;')
        s=s.replace('T351::Destroy();}', 'T351::Destroy();} snapshot_pools.erase(this);')
        # Both platform bodies are preserved, but only Switch is compiled.
        s=re.sub(r'gpu_modified_ranges.Add\(([^;]+)\);',r'{ T1285::Written(\1); gpu_modified_ranges.Add(\1); }',s)
        old='''        ++T400::imported_hit; T400::imported_bytes += size;
        Buffer& b=slot_buffers[imported_ids.at(this)];'''
        new='''        if (T1285::enabled && T1285::consumer && T1285::preparation && !T1285::preparation->recorded) {
            ++T1285::counts.considered;
            if (is_written || is_texel_buffer || !size || !T1285::Untouched(device_addr,size)) {
                ++T1285::counts.excluded;
            } else if (IsRegionGpuModified(device_addr,size) || gpu_modified_ranges.Intersects(device_addr,size)) {
                ++T1285::counts.dirty;
            } else if (texture_cache.FindImageFromRange(device_addr,size)) {
                ++T1285::counts.image;
            } else if (size>4*1024*1024) {
                ++T1285::counts.pressure;
            } else {
                // CPU is authoritative: no historical/pending GPU writer, image,
                // readback, DMA or writable alias. Never invalidate CPU dirty data.
                // Nonblocking Map cannot submit/advance the consumer's tick.
                auto& pool=snapshot_pools[this];
                if (!pool) pool=std::make_unique<StreamBuffer>(instance,scheduler,MemoryUsage::Stream,4*1024*1024);
                const auto [data,offset]=pool->Map(size,instance.StorageMinAlignment(),false);
                if (data) {
                    T1285::preparation->Track(pool.get(),[](void* p,uint64_t tick){
                        static_cast<StreamBuffer*>(p)->SealSnapshots(tick);
                    });
                    memory->CopySparseMemory(device_addr,data,size);
                    pool->CommitSnapshot(); // flush now; completion tick remains unresolved
                    ++T1285::counts.copied; T1285::counts.bytes+=size;
                    T1285::counts.max_copy=std::max<uint64_t>(T1285::counts.max_copy,size);
                    T1285::counts.high_offset=std::max<uint64_t>(T1285::counts.high_offset,offset+size);
                    return {pool.get(),static_cast<u32>(offset)};
                }
                ++T1285::counts.pressure;
            }
        }
        ++T400::imported_hit; T400::imported_bytes += size;
        Buffer& b=slot_buffers[imported_ids.at(this)];'''
        assert s.count(old)==2
        s=s.replace(old,new)
        return '#include "t1285_snapshot.h"\n'+s
    assert 'vk_rasterizer.cpp' in member
    # One preparation encloses ALL early returns, resource setup, direct and
    # indirect argument fetch, pipeline binding and actual consuming commands.
    s,n=re.subn(r'(void Rasterizer::(?:Draw|DrawIndirect|DispatchDirect|DispatchIndirect)\([^{}]*\) \{)',r'\1\n    T1285::Preparation snapshot_preparation;',s)
    assert n==8,n
    s,n=re.subn(r'(cmdbuf\.(?:draw\w*|dispatch\w*)\([^;]+;)',r'\1\n        snapshot_preparation.Consumed(scheduler.CurrentTick());',s)
    assert n==16,n
    s=once(s,'    set_write_index = 0;','''    // Recompute before every draw/dispatch across ALL stages. With any writable
    // binding we conservatively exclude the whole consumer, including disjoint ones.
    T1285::consumer=false;
    if (T1285::enabled) {
        bool safe=true;
        for (const auto* info : pipeline->GetStages()) {
            if (!info) continue;
            if (info->uses_dma) T1285::uncertain=true; // unbounded writes, sticky
            if (info->uses_dma || !info->images.empty()) safe=false;
            for (const auto& desc : info->buffers)
                if (desc.IsSpecial() || desc.is_written || desc.is_formatted) safe=false;
        }
        T1285::consumer=safe && !T1285::uncertain;
        if (!T1285::consumer) ++T1285::counts.excluded;
    }
    const bool snapshot_consumer=T1285::consumer;
    T1285::consumer=false;
    set_write_index = 0;''')
    # Permit is enabled only inside BindBuffers; EndRendering/BindTextures cannot use it.
    s=once(s,'    for (auto& [stage, buffer_binding] : buffer_stages) {','    for (auto& [stage, buffer_binding] : buffer_stages) {\n        T1285::consumer=snapshot_consumer;')
    s=once(s,'        BindBuffers(*stage, buffer_binding, push_data);','        BindBuffers(*stage, buffer_binding, push_data);\n        T1285::consumer=false;')
    # Clear stale permits at every resource call, including optimized exits.
    s=once(s,'bool Rasterizer::BindResources(const Pipeline* pipeline) {','bool Rasterizer::BindResources(const Pipeline* pipeline) {\n    T1285::consumer=false;')
    s=once(s,'void Rasterizer::OnSubmit() {','''void Rasterizer::OnSubmit() {
    if(T1285::enabled && (++T1285::counts.submits % 1024)==0) {
        const auto& c=T1285::counts;
        LOG_INFO(Render_Vulkan,"T1285 aggregate submits={} considered={} copied={} bytes={} excluded={} dirty={} image={} pressure={} high_offset={} max_copy={} history_bytes={} uncertain={} pool_bytes=67108864 extra_pool_bytes=0",
            c.submits,c.considered,c.copied,c.bytes,c.excluded,c.dirty,c.image,c.pressure,
            c.high_offset,c.max_copy,T1285::writes.capacity()*sizeof(T1285::Range),T1285::uncertain);
    }''')
    # Preserve historical image aliases even when caches later retire the image.
    s=s.replace('image.binding.is_target = 1u;','image.binding.is_target = 1u;\n        T1285::Written(image.info.guest_address,image.info.guest_size);')
    s=s.replace('image->binding.is_bound = 1u;','image->binding.is_bound = 1u;\n            T1285::Written(image->info.guest_address,image->info.guest_size);')
    for name in ['image1','dst_image','write_image']:
        s=s.replace(name+'.flags |= VideoCore::ImageFlagBits::GpuModified', 'T1285::Written('+name+'.info.guest_address,'+name+'.info.guest_size);\n    '+name+'.flags |= VideoCore::ImageFlagBits::GpuModified')
    return '#include "t1285_snapshot.h"\n'+s.replace('pool_bytes=67108864 extra_pool_bytes=0','pool_bytes=4194304 extra_pool_bytes=4194304')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--reuse-controls',type=Path);a=ap.parse_args();o=a.out;o.mkdir(parents=True,exist_ok=True)
    assert sha(CONTROL)==HASH
    plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
    members=['backend.cpp.o','src__video_core__buffer_cache__buffer.cpp.o','src__video_core__buffer_cache__buffer_cache.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o']
    native=o/'native';native.mkdir(exist_ok=True);run([PREFIX+'ar','x',str(CONTROL)],cwd=native)
    source=o/'source';source.mkdir(exist_ok=True);shutil.copyfile(HERE/'t1285_snapshot.h',source/'t1285_snapshot.h')
    h=BASE/'tree/video_core/buffer_cache/buffer.h'
    hs=once(h.read_text(),'    void Commit();','''    void Commit();
    // Pending watches cannot be retired by intermediate Flush/Finish.
    void CommitSnapshot();
    void SealSnapshots(u64 tick);
private:
    void CommitTick(u64 tick);
public:''')
    dsth=source/'video_core/buffer_cache/buffer.h';dsth.parent.mkdir(parents=True,exist_ok=True);dsth.write_text(hs)
    rows=[]
    for x in plan:
        if x['member'] not in members:continue
        m=x['member'];c=x['original_command'].copy();src=Path(c[c.index('-c')+1]);base=o/('control-'+m)
        c[c.index('-o')+1]=str(base);c[c.index('-MF')+1]=str(base)+'.d'
        if a.reuse_controls:
            old=json.loads((a.reuse_controls/'receipt.json').read_text());row=next(r for r in old['objects'] if r['member']==m)
            assert sha(src)==row['source_sha256']
            shutil.copyfile(a.reuse_controls/('control-'+m),base)
        else:run(c,o/(m+'.control.log'))
        assert sha(base)==sha(native/m)==x['native_sha256'],m
        dst=source/src.name;dst.write_text(patch(m,src.read_text()))
        c.insert(1,'-I'+str(source));c[c.index('-c')+1]=str(dst);c[c.index('-o')+1]=str(o/m);c[c.index('-MF')+1]=str(o/m)+'.d';run(c,o/(m+'.log'))
        assert 'AArch64' in run([PREFIX+'readelf','-h',str(o/m)])
        assert '.gnu.lto_' not in run([PREFIX+'readelf','-SW',str(o/m)])
        rows.append(dict(member=m,source=str(src),source_sha256=sha(src),patched_sha256=sha(dst),control_sha256=sha(base),object_sha256=sha(o/m),command=c))
    assert len(rows)==4
    lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(CONTROL,lib);run([PREFIX+'ar','rD',str(lib),*[str(o/m) for m in members]]);run([PREFIX+'ranlib','-D',str(lib)])
    verify=o/'verify';verify.mkdir(exist_ok=True);run([PREFIX+'ar','x',str(lib)],cwd=verify)
    changed=[p.name for p in native.iterdir() if sha(p)!=sha(verify/p.name)];assert sorted(changed)==sorted(members)
    (o/'receipt.json').write_text(json.dumps(dict(task='T1299 (tick consumidor del snapshot)',control_sha256=HASH,archive_sha256=sha(lib),changed=changed,unchanged=len(list(native.iterdir()))-4,objects=rows,header_original_sha256=sha(h),header_patched_sha256=sha(dsth),layout='methods only; no fields or virtual functions added',snapshot_header_sha256=sha(source/'t1285_snapshot.h')),indent=2)+'\n')
    print('PASS exact104 controls, four native Switch objects; no NRO linked')
if __name__=='__main__':main()
