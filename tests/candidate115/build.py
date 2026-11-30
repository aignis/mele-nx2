"""Candidate 115: isolated exact104 delta; Switch archive only, never link/deploy."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from audit_base import ARCHIVE, BASE, EXPECTED, PREFIX

HERE = Path(__file__).resolve().parent
MEMBERS = ['backend.cpp.o'] + ['src__video_core__' + x + '.cpp.o' for x in [
    'buffer_cache__buffer', 'buffer_cache__buffer_cache', 'texture_cache__texture_cache',
    'renderer_vulkan__vk_rasterizer', 'renderer_vulkan__vk_instance', 'amdgpu__liverpool']]


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s, old, new):
    assert old in s, old
    return s.replace(old, new)


def patch(member, s):
    if member == 'backend.cpp.o':
        s = once(s, '  next->gpu=std::make_unique<AmdGpu::Liverpool>();',
                 '  Candidate115::Freeze("sdmc:/switch/me1-115-a.cfg", "sdmc:/switch/me1-115-b.cfg");\n'
                 '  next->gpu=std::make_unique<AmdGpu::Liverpool>();')
    elif member.endswith('__buffer.cpp.o'):
        s = once(s, 'std::pair<u8*, u64> StreamBuffer::Map', '''void StreamBuffer::Seal115(u64 tick) {
    for (size_t i=0; i<current_watch_cursor; ++i)
        if (current_watches[i].tick==UINT64_MAX) current_watches[i].tick=tick;
    if (invalidation_mark) for (size_t i=0; i<*invalidation_mark; ++i)
        if (previous_watches[i].tick==UINT64_MAX) previous_watches[i].tick=tick;
}
void StreamBuffer::Rotate115() {
    // A pending CPU preparation cannot wait for its own not-yet-recorded use.
    // Keep its backing allocation in the existing scheduler retirement queue.
    // No handle is overwritten in place, and no pending bytes are recycled.
    auto old = std::make_unique<Buffer>(std::move(static_cast<Buffer&>(*this)));
    Buffer replacement(*instance, *scheduler, usage, 0, AllFlags, size_bytes);
    static_cast<Buffer&>(*this) = std::move(replacement);
    Candidate115::Retire(*scheduler,[old=std::move(old)]() mutable {old.reset();});
    offset=0; current_watch_cursor=0; invalidation_mark.reset(); wait_cursor=0; wait_bound=0;
    ++Candidate115::rotations;
}
std::pair<u8*, u64> StreamBuffer::Map''')
        s = once(s, '    if (usage == MemoryUsage::DeviceLocal) T31::Peak', '''    if (Candidate115::Preparing(scheduler)) {
        Candidate115::preparation->Track(this, [](void* p, uint64_t t) {
            static_cast<StreamBuffer*>(p)->Seal115(t);
        });
        // Pin the whole generation conservatively, including older watches.
        for (size_t i=0; i<current_watch_cursor; ++i) current_watches[i].tick=UINT64_MAX;
        if (invalidation_mark) for (size_t i=0; i<*invalidation_mark; ++i)
            previous_watches[i].tick=UINT64_MAX;
        const auto aligned = alignment ? Common::AlignUp(offset, alignment) : offset;
        // A previous generation may overlap even without a new wrap.
        if (aligned > size_bytes-size || invalidation_mark) Rotate115();
    }
    if (usage == MemoryUsage::DeviceLocal) T31::Peak''')
        # Protect the existing normal ring too: repeated failed wraps may not
        # throw away the live previous generation, and coalescing uses last watch.
        s = once(s, '    if (offset + size > this->size_bytes) {', '''    if (offset + size > this->size_bytes) {
        if (Candidate115::a && !WaitPendingOperations(this->size_bytes, allow_wait)) return {nullptr,0};''')
        s = s.replace('current_watches[current_watch_cursor].',
                      'current_watches[current_watch_cursor - (Candidate115::a ? 1 : 0)].')
        s = once(s, '    offset += mapped_size;', '''    const u64 retirement = Candidate115::Preparing(scheduler) ? UINT64_MAX : scheduler->CurrentTick();
    offset += mapped_size;''')
        start=s.index('void StreamBuffer::Commit()');end=s.index('void StreamBuffer::ReserveWatches',start)
        body=s[start:end].replace('== scheduler->CurrentTick()', '== retirement').replace('watch.tick = scheduler->CurrentTick();', 'watch.tick = retirement;')
        s=s[:start]+body+s[end:]
    elif member.endswith('__buffer_cache.cpp.o'):
        s=s.replace('scheduler.DeferOperation([this, destroy,', 'Candidate115::Retire(scheduler,[this, destroy,')
        s=s.replace('scheduler.DeferOperation([this, buffer_id]', 'Candidate115::Retire(scheduler,[this, buffer_id]')
        s=s.replace('scheduler.DeferOperation([buffer =', 'Candidate115::Retire(scheduler,[buffer =')
    elif member.endswith('__texture_cache.cpp.o'):
        s=s.replace('scheduler.DeferOperation([this, reclaim,', 'Candidate115::Retire(scheduler,[this, reclaim,')
        s=s.replace('scheduler.DeferOperation([this, image_id]', 'Candidate115::Retire(scheduler,[this, image_id]')
    elif member.endswith('__vk_rasterizer.cpp.o'):
        s,n=re.subn(r'((?:void|bool) Rasterizer::(?:Draw|DrawIndirect|DispatchDirect|DispatchIndirect|Resolve|DepthStencilCopy|FillBuffer|CopyBuffer|ProcessDownloadImages|EliminateFastClear|ReadMemory|InvalidateMemory)\([^{}]*\) \{)',
                    r'\1\n    Candidate115::Preparation preparation115{scheduler};',s)
        assert n==24,n
        s,n=re.subn(r'(cmdbuf\.(?:draw\w*|dispatch\w*)\([^;]+;)',
                    r'\1\n    preparation115.Consumed(scheduler.CurrentTick());',s);assert n==16,n
        s,n=re.subn(r'(cmdbuf\.dispatch(?:Indirect)?\([^;]+;)',r'\1\n    Candidate115::AfterDispatch(cmdbuf);',s)
        assert n==4,n
        s=once(s, '                std::memset(data, 0, lds_size);',
                    '                std::memset(data, 0, lds_size);\n                if(Candidate115::a) lds_buffer.Commit();')
        s=once(s,'void Rasterizer::OnSubmit() {','''void Rasterizer::OnSubmit() {
+    const auto& journal_counts115=T1285::counts;
    Journal115::Publish({uint64_t(Candidate115::a),uint64_t(Candidate115::b),uint64_t(T1285::enabled),
        Candidate115::preparations.load(),Candidate115::kept_retirements.load(),Candidate115::rotations.load(),
        Candidate115::barriers.load(),Candidate115::invalid_destinations.load(),journal_counts115.considered,
        journal_counts115.copied,journal_counts115.bytes,journal_counts115.excluded,journal_counts115.dirty,
        journal_counts115.image,journal_counts115.pressure,uint64_t(T1285::uncertain)});
    static uint64_t coverage_submits115{};
+    if((++coverage_submits115 % 1024)==0) Candidate115::Evidence(
+        "115 coverage submits=%llu A=%u B=%u preparations=%llu kept_retirements=%llu arena_rotations=%llu barriers=%llu invalid_destinations=%llu\\n",
+        (unsigned long long)coverage_submits115,Candidate115::a,Candidate115::b,
+        (unsigned long long)Candidate115::preparations.load(),(unsigned long long)Candidate115::kept_retirements.load(),
+        (unsigned long long)Candidate115::rotations.load(),(unsigned long long)Candidate115::barriers.load(),
+        (unsigned long long)Candidate115::invalid_destinations.load());'''.replace('\n+','\n'))
        # Barrier implementation follows Vulkan declarations, never affects HLE skips.
        s=once(s, 'namespace Vulkan {', '#include "barrier115.h"\nnamespace Vulkan {')
    elif member.endswith('__vk_instance.cpp.o'):
        s=once(s, '    const auto robustness2_features = feature_chain.get<vk::PhysicalDeviceRobustness2FeaturesEXT>();', '''    const auto robustness2_features = feature_chain.get<vk::PhysicalDeviceRobustness2FeaturesEXT>();
    Candidate115::Evidence("115 robustness2 support buffer=%u image=%u null=%u requested buffer=1 image=1 null=1 baseline=104\\n",
        unsigned(robustness2_features.robustBufferAccess2), unsigned(robustness2_features.robustImageAccess2),unsigned(robustness2_features.nullDescriptor));''')
        s=once(s, '    auto [device_result, dev] = physical_device.createDeviceUnique(device_chain.get());', '''    auto [device_result, dev] = physical_device.createDeviceUnique(device_chain.get());
    Candidate115::Evidence("115 robustness2 device_result=%d effective_buffer=%u effective_image=%u\\n",int(device_result),
        unsigned(device_result==vk::Result::eSuccess),unsigned(device_result==vk::Result::eSuccess));''')
    elif member.endswith('__liverpool.cpp.o'):
        # Observe destinations at decode, including release fallback/GDS routes.
        # The guest mapping union is checked without changing packet writes.
        s=once(s, 'namespace AmdGpu {', '''namespace Candidate115 {
static void CheckDestination(const char* kind, uint64_t addr, uint64_t bytes) {
    static std::array<std::atomic<uint64_t>,3> reported{};
    Destination(addr,bytes,[](uint64_t a,uint64_t n) {
        if(a<Core::Memory::ManagedMinimum || a>T8::guest_size || n>T8::guest_size-a) return false;
        const auto end=a+n;
        while(a<end) {
            uint64_t next=a;
            for(auto r:T8::mapped) if(r.begin<=a && r.end>next) next=r.end;
            if(next==a) return false;
            a=std::min(next,end);
        }
        return true;
    },[kind](uint64_t a,uint64_t n) {
        const size_t index=kind[0]=='E' ? 0 : kind[0]=='R' ? 1 : 2;
        if(reported[index].fetch_add(1)>=32) return; // exact first 32 per opcode; total remains counted
        Candidate115::Evidence("115 unmapped_destination kind=%s address=0x%llx bytes=%llu\\n",kind,
                     (unsigned long long)a,(unsigned long long)n);
    });
}
}
namespace AmdGpu {''')
        s=once(s, 'const auto* event_eop = reinterpret_cast<const PM4CmdEventWriteEop*>(header);', '''const auto* event_eop = reinterpret_cast<const PM4CmdEventWriteEop*>(header);
                Candidate115::CheckDestination("EOP",(uint64_t(event_eop->address_lo)|(uint64_t(event_eop->address_hi)<<32)),
                    event_eop->data_sel.Value()==DataSelect::None ? 0 : event_eop->data_sel.Value()==DataSelect::Data32Low ? 4 : 8);''')
        s=once(s, 'const auto* release_mem = reinterpret_cast<const PM4CmdReleaseMem*>(header);', '''const auto* release_mem = reinterpret_cast<const PM4CmdReleaseMem*>(header);
            Candidate115::CheckDestination("RELEASE_MEM",release_mem->Address<VAddr>(),
                release_mem->data_sel.Value()==DataSelect::None ? 0 :
                release_mem->data_sel.Value()==DataSelect::GdsMemStore ? uint64_t(release_mem->num_dw)*4 :
                release_mem->data_sel.Value()==DataSelect::Data32Low ? 4 : 8);''')
        s=once(s, 'const u32 data_size = (header->type3.count.Value() - 2) * 4;', '''const u32 data_size = (header->type3.count.Value() - 2) * 4;
                Candidate115::CheckDestination("WRITE_DATA",write_data->Address<VAddr>(),
                    write_data->wr_one_addr.Value() && data_size ? 4 : data_size);''')
    else: raise AssertionError(member)
    return '#include "candidate115.h"\n'+s


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    o=args.out.resolve();o.mkdir(parents=True,exist_ok=True)
    assert sha(ARCHIVE)==EXPECTED
    plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
    source=o/'source';source.mkdir(exist_ok=True)
    for name in ['candidate115.h','barrier115.h']:shutil.copyfile(HERE/name,source/name)
    for name,old,new in [
        ('video_core/buffer_cache/buffer.h','    void Commit();','    void Commit();\n    void Seal115(u64 tick);\n    void Rotate115();'),
]:
        dst=source/name;dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_text(once((BASE/'tree'/name).read_text(),old,new))
    native=o/'native';native.mkdir(exist_ok=True)
    subprocess.run([PREFIX+'ar','x',str(ARCHIVE)],cwd=native,check=True)
    rows=[]
    for row in plan:
        m=row['member']
        if m not in MEMBERS:continue
        c=row['original_command'].copy();original=Path(c[c.index('-c')+1]);control=o/('control-'+m)
        c[c.index('-o')+1]=str(control);c[c.index('-MF')+1]=str(control)+'.d'
        with (o/(m+'.control.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
        assert sha(control)==sha(native/m)==row['native_sha256'],m
        dst=source/original.name;dst.write_text(patch(m,original.read_text()))
        c.insert(1,'-I'+str(source));c[c.index('-c')+1]=str(dst);c[c.index('-o')+1]=str(o/m);c[c.index('-MF')+1]=str(o/m)+'.d'
        with (o/(m+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
        assert 'AArch64' in subprocess.check_output([PREFIX+'readelf','-h',str(o/m)],text=True)
        assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(o/m)],text=True)
        rows.append(dict(member=m,original=str(original),source_sha256=sha(original),control_sha256=sha(control),patched_sha256=sha(dst),object_sha256=sha(o/m),command=c))
        print('PASS',m,flush=True)
    assert len(rows)==len(MEMBERS)
    lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(ARCHIVE,lib)
    subprocess.run([PREFIX+'ar','rD',str(lib),*[str(o/m) for m in MEMBERS]],check=True)
    subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
    verify=o/'verify';verify.mkdir(exist_ok=True);subprocess.run([PREFIX+'ar','x',str(lib)],cwd=verify,check=True)
    changed=[p.name for p in native.iterdir() if sha(p)!=sha(verify/p.name)]
    assert sorted(changed)==sorted(MEMBERS)
    (o/'receipt.json').write_text(json.dumps(dict(candidate='115 (retirada, barreras y robustez)',base_sha256=EXPECTED,
        archive_sha256=sha(lib),changed=changed,unchanged=len(list(native.iterdir()))-len(changed),objects=rows,
        config=dict(A='OFF frozen at boot',B='OFF frozen at boot',C='pending; robustness2 unchanged from exact104'),
        status='UNREVIEWED; NO DEPLOY; GPU and performance validation pending'),indent=2)+'\n')

if __name__=='__main__':
    raise SystemExit('OBSOLETE exact104 candidate: T1311 requires prepare111.py on corrected111; no composition')
