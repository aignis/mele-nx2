# T37: real Vulkan readback / guest 0x110912 ownership regression on ad4b4a71.
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os, sys, subprocess, json, shutil, hashlib, re, struct, zlib, threading

project = Path(__file__).resolve().parents[1]
root = Path(sys.argv[1]).resolve()
assert not root.exists(), f"destination already exists: {root}"
assert str(root).startswith(str(Path.home()) + '/'), f"must build in WSL ext4 home: {root}"
root.mkdir()

base = Path.home() / 'e3-t8-videocore-20261123'
o2 = Path.home() / 'e3-t8b-o2-v2-20261123'
up = Path.home() / 'e3-t5-f952-20261123/upstream'
build = up.parent / 'build'
old = Path.home() / 'e3-t8b-nodrain-native-20261123'


env = dict(os.environ, T8_OVERLAY_ROOT=str(root), TMPDIR=str(root), T8_DRAIN_OVERLAY_INPUT=str(project / 'scripts/t8_drain_overlay.py'), T8_DRAIN_LIBRARY=str(Path.home() / 'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a'),
           DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64')
commands = []
commands_lock = threading.Lock()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(cmd, label, cwd=None, extra=None, timeout=900, expected=0):
    cmd = [str(x) for x in cmd]
    e = dict(env)
    e.update(extra or {})
    p = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout)
    out = p.stdout + p.stderr
    (root / (label + '.log')).write_text(out)
    with commands_lock:
        commands.append(dict(command=cmd, cwd=str(cwd), extra=extra, exit=p.returncode))
        (root / 'commands.json').write_text(json.dumps(commands, indent=2))
        print(label, p.returncode, flush=True)
    assert p.returncode == expected, (label, out[-2400:])
    return out

# 1. Verify base O2 archive and generate real overlay (drain + dirty scanner, NO persistent cache)
archive_base = Path.home() / 'e2-cache-rename-sw2-v3/libshadps4_videocore_sw2.a'
assert sha(archive_base) == '4b91fd7cc2f132f98b35c96255c4b5cb94296de12b528d2edcca0bc2a64e2976'
run(['python3', project / 'scripts/t8_prepare_overlay.py'], 'overlay')
assert (root / 'include/t8_dirty_scanner.h').exists()
assert (root / 'include/t8_cache_io.h').exists()

# 2. Build PC real-overlay objects (with no-op PageManager, clean PC cache, -DT8_DIRTY_SCANNER_TEST)
pc = root / 'native'
pc.mkdir()
shutil.copytree(old / 'src', pc / 'src')
shutil.copy2(project / 'renderer/switch_videocore/abi/backend.cpp', pc / 'src/backend.cpp')
shutil.copy2(old / 'readback.o', pc / 'readback.o')


# Test-only entry to the actual async-named download; no model copy implementation.
hp=root/'include/video_core/buffer_cache/buffer_cache.h';ht=hp.read_text()
needle='private:\n    template <typename Func>'
wrapper='#ifdef T37_READBACK_TEST\n    void T37Download(VAddr address,u32 size);\n#endif\n'
assert needle in ht;hp.write_text(ht.replace(needle,wrapper+needle,1))
for buffer_source in [root/'src/video_core/buffer_cache/buffer_cache.cpp',root/'t37-baseline-buffer-cache.cpp']:
 buffer_source.write_text(buffer_source.read_text()+'\n#ifdef T37_READBACK_TEST\nvoid VideoCore::BufferCache::T37Download(VAddr address,u32 size) {auto& b=slot_buffers[FindBuffer(address,size)];DownloadBufferMemory<true>(b,address,size); }\n#endif\n')
memory_source=(up/'src/core/memory.cpp').read_text()
a=memory_source.index('bool MemoryManager::TryWriteBacking(');b=memory_source.index('\nPAddr MemoryManager::PoolExpand(',a)
body=memory_source[a:b]
needle='    const VAddr virtual_addr = std::bit_cast<VAddr>(address);'
assert body.count(needle)==1
body=body.replace(needle,needle+'\n    t37_before_try_write(virtual_addr, data, size);')
assert body.count('    return true;')==1
body=body.replace('    return true;','    t37_after_try_write(virtual_addr);\n    return true;')
(pc/'src/memory.cpp').write_text('extern "C" void t37_before_try_write(unsigned long,const void*,unsigned long);\nextern "C" void t37_after_try_write(unsigned long);\n'+memory_source[:a]+body+memory_source[b:])
env_prefix=(project/'renderer/switch_videocore/tests/dirty_scanner_regressions.cpp').read_text().split('void assert_zero_anomalies')[0]+'\n} // namespace\n'
(pc/'src/env_prefix.h').write_text(env_prefix)

# Copy ONLY the overlay headers needed on PC (never Switch platform stubs like sdl_window.h/core/memory.h)
pc_inc = root / 'pc-inc'
for rel in [
    't8_dirty_scanner.h',
    't8_guest_write_lease.h',
    'lift_vc_memory_lease.h',
    't8_frame_profile.h',
    't8_fps_hud.h',
    't8_invalidation_queue.h',
    't8_shutdown_guard.h',
    'lift_vc_profile.h',
    't8_cache_io.h',
    't8_cache_identity.h',
    'common/serdes.h',
    'video_core/cache_storage.h',
    'video_core/renderer_vulkan/vk_pipeline_cache.h',
    'video_core/texture_cache/image.h',
    'video_core/amdgpu/liverpool.h',
    'video_core/renderer_vulkan/vk_rasterizer.h',
    'video_core/buffer_cache/buffer_cache.h',
    'video_core/texture_cache/texture_cache.h',
]:
    dst = pc_inc / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / 'include' / rel, dst)

# Write a no-op PageManager for PC so Linux mprotect traps NEVER interfere with dirty scanner tests!
(pc / 'src/page_manager_noop.cpp').write_text('''#include <bit>
#include <cstdio>
#include "video_core/page_manager.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
namespace VideoCore {
struct PageManager::Impl { Vulkan::Rasterizer* rasterizer{}; };
PageManager::PageManager(Vulkan::Rasterizer* r) : impl(std::make_unique<Impl>(Impl{r})) {
    std::fprintf(stderr, "T8_PC_NOOP_PAGEMANAGER active (zero mprotect traps)\\n");
}
PageManager::~PageManager() = default;
void PageManager::OnGpuMap(VAddr, size_t) {}
void PageManager::OnGpuUnmap(VAddr addr, size_t size) {
    if (impl && impl->rasterizer) impl->rasterizer->GetDirtyScanner().OnUnmap(addr, size);
}
template <bool track> void PageManager::UpdatePageWatchers(VAddr, u64) const {}
template <bool track, bool read> void PageManager::UpdatePageWatchersForRegion(VAddr, RegionBits&) const {}
template void PageManager::UpdatePageWatchers<true>(VAddr, u64) const;
template void PageManager::UpdatePageWatchers<false>(VAddr, u64) const;
template void PageManager::UpdatePageWatchersForRegion<true, true>(VAddr, RegionBits&) const;
template void PageManager::UpdatePageWatchersForRegion<true, false>(VAddr, RegionBits&) const;
template void PageManager::UpdatePageWatchersForRegion<false, true>(VAddr, RegionBits&) const;
template void PageManager::UpdatePageWatchersForRegion<false, false>(VAddr, RegionBits&) const;
}
''')

prior = json.loads((old / 'commands.json').read_text())
flags = [('-O2' if x in ['-O0', '-O1', '-O3'] else x).replace(str(old), str(pc)) for x in prior[0]['command'][:-4]]
flags[1:1] = ['-DT37_READBACK_TEST', '-O2', '-DME1_PC_PIPELINE_CACHE_OVERLAY', '-DT8_CACHE_HORIZON_TEST', '-I' + str(up / 'externals/xxhash'), '-DT8_DIRTY_SCANNER_TEST', '-I' + str(pc_inc), '-I' + str(project / 'renderer/switch_videocore/abi'), '-I' + str(project)]

pc_items = [
    ('backend', pc / 'src/backend.cpp'),
    ('liverpool', root / 'src/video_core/amdgpu/liverpool.cpp'),
    ('rasterizer', root / 'src/video_core/renderer_vulkan/vk_rasterizer.cpp'),
    ('shader_hle', root / 'src/video_core/renderer_vulkan/vk_shader_hle.cpp'),
    ('pipeline_cache', root / 'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp'),
    ('pipeline_serialization', root / 'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'),
    ('cache_storage', root / 'src/video_core/cache_storage.cpp'),
    ('image', root / 'src/video_core/texture_cache/image.cpp'),
    ('fault_manager', up / 'src/video_core/buffer_cache/fault_manager.cpp'),
    ('buffer', root / 'src/video_core/buffer_cache/buffer_cache.cpp'),
    ('texture', root / 'src/video_core/texture_cache/texture_cache.cpp'),
    ('page_manager', pc / 'src/page_manager_noop.cpp'),
    ('videoout', up / 'src/core/libraries/videoout/driver.cpp'),
    ('presenter', up / 'src/video_core/renderer_vulkan/vk_presenter.cpp'),
    ('memory', pc / 'src/memory.cpp'),
    ('regressions', project / 'renderer/switch_videocore/tests/dirty_scanner_regressions.cpp'),
    ('bank', project / 'tests/t37_readback/bank.cpp'),
]
pc_objs = {name: pc / (name + '.o') for name, _ in pc_items}
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(run, [*flags, '-c', src_path, '-o', pc_objs[name]], 'pc-' + name) for name, src_path in pc_items]
    for fut in futs:
        fut.result()

def link_pc(main_obj, out_bin, label):
    cmd = []
    replacements = {
        'CMakeFiles/shadps4.dir/src/video_core/texture_cache/image.cpp.o': str(pc_objs['image']),
        'CMakeFiles/shadps4.dir/src/video_core/cache_storage.cpp.o': str(pc_objs['cache_storage']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp.o': str(pc_objs['pipeline_serialization']),
        'CMakeFiles/shadps4.dir/src/video_core/amdgpu/liverpool.cpp.o': str(pc_objs['liverpool']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_rasterizer.cpp.o': str(pc_objs['rasterizer']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_shader_hle.cpp.o': str(pc_objs['shader_hle']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_pipeline_cache.cpp.o': str(pc_objs['pipeline_cache']),
        'CMakeFiles/shadps4.dir/src/video_core/buffer_cache/fault_manager.cpp.o': str(pc_objs['fault_manager']),
        'CMakeFiles/shadps4.dir/src/video_core/buffer_cache/buffer_cache.cpp.o': str(pc_objs['buffer']),
        'CMakeFiles/shadps4.dir/src/video_core/texture_cache/texture_cache.cpp.o': str(pc_objs['texture']),
        'CMakeFiles/shadps4.dir/src/video_core/page_manager.cpp.o': str(pc_objs['page_manager']),
        'CMakeFiles/shadps4.dir/src/core/libraries/videoout/driver.cpp.o': str(pc_objs['videoout']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_presenter.cpp.o': str(pc_objs['presenter']),
        'CMakeFiles/shadps4.dir/src/core/memory.cpp.o': str(pc_objs['memory']),
    }
    hit = set()
    for token in prior[3]['command']:
        t = token.replace(str(old), str(pc))
        for suffix, repl in replacements.items():
            if t.endswith(suffix):
                t = repl
                hit.add(suffix)
                break
        if t == str(pc / 'backend.o'):
            t = str(pc_objs['backend'])
        elif t == str(pc / 'main.o'):
            t = str(main_obj)
        elif t == str(pc / 'native-replay'):
            t = str(out_bin)
        cmd.append(t)
    assert len(hit) == len(replacements), (hit, set(replacements) - hit)
    cmd.append(str(pc/'guest_store.o'))
    run(cmd, label, cwd=build)


run(['/usr/bin/clang-19','-c',project/'tests/t37_readback/guest_110912.S','-o',pc/'guest_store.o'],'guest-asm')
run([*flags,'-c',root/'t37-baseline-buffer-cache.cpp','-o',pc/'baseline-buffer.o'],'pc-baseline-buffer')
fixed=pc_objs['buffer'];pc_objs['buffer']=pc/'baseline-buffer.o'
link_pc(pc_objs['bank'],pc/'baseline-bank','link-baseline')
pc_objs['buffer']=fixed
link_pc(pc_objs['bank'],pc/'fixed-bank','link-fixed')
run([*flags,'-c',up/'src/core/memory.cpp','-o',pc/'control-memory.o'],'pc-control-memory')
original_memory=pc_objs['memory'];pc_objs['memory']=pc/'control-memory.o'
link_pc(pc_objs['regressions'],pc/'regressions','link-controls')
pc_objs['memory']=original_memory
results={}
cases=[('baseline-raw','baseline-bank','raw','sync',42),('late-only','baseline-bank','late','sync',42),('fixed-sync','fixed-bank','fixed','sync',0),('fixed-async-entry','fixed-bank','fixed','async',0),('fixed-raw-negative','fixed-bank','raw','sync',42)]
for label,binary,mode,path,expected in cases:
 rd=pc/label;rd.mkdir();(rd/'user-data').mkdir()
 extra=dict(SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 log=run(['/usr/bin/xvfb-run','-a','-e',rd/'xvfb.log',pc/binary,mode,path],label,cwd=rd,extra=extra,expected=expected,timeout=90)
 assert 'T37_TRY_WRITE entered' in log and 'T37_TRY_WRITE copied=1' in log and 'T37_GUEST executed pc=110912' in log
 if expected==0:assert 'writer_blocked=1 disjoint_progress=1' in log
 assert (rd/'guest-instruction.bin').read_bytes()==bytes.fromhex('c5f811442f14c3')
 final=(rd/'final.bin').read_bytes();wanted=(rd/'expected.bin').read_bytes()
 difference=sum(a!=b for a,b in zip(final,wanted));assert difference==(0 if expected==0 else 16)
 copy_tid=int(re.search(r'T37_TRY_WRITE entered[^\n]*tid=([0-9]+)',log)[1]);guest_tid=int(re.search(r'T37_GUEST attempt[^\n]*tid=([0-9]+)',log)[1]);assert copy_tid!=guest_tid
 results[label]=dict(copy_tid=copy_tid,guest_tid=guest_tid,exit_code=expected,mismatching_bytes=difference,final_sha256=sha(rd/'final.bin'),expected_sha256=sha(rd/'expected.bin'),binary_sha256=sha(pc/binary),real_pc='0x110912',instruction_bytes='c5f811442f14',guest_thread_and_copy_thread_distinct=True)
run(['/usr/bin/objdump','-D','-b','binary','-m','i386:x86-64','--adjust-vma=0x110912',pc/'fixed-sync/guest-instruction.bin'],'instruction-disassembly')
rd=pc/'controls';rd.mkdir();(rd/'user-data').mkdir()
run(['/usr/bin/xvfb-run','-a','-e',rd/'xvfb.log',pc/'regressions'],'existing-controls',cwd=rd,extra=dict(SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data')),timeout=180)
(root/'summary.json').write_text(json.dumps(dict(base='ad4b4a71f0f16dbad3252dcfc5f277a14500013a',results=results,contract='Readback intent owns the byte interval before recording until final TryWriteBacking; a later participating guest store must run afterward. Raw ad4b4a71 guest stores remain unprotected until E1 integrates the acquire/release contract.',arm_ordering_hardware_verified=False),indent=2)+'\n')
print('T37_COMPLETE',flush=True)

# Compile only the affected Switch objects: no NRO or composed renderer archive.
c=json.loads((base/'toolchain-flags.json').read_text())
sw=[('-O2' if x=='-O0' else x).replace(str(base/'include'),str(root/'include')) for x in c['flags']]
sw+=['-mno-outline-atomics','-D__SWITCH2__','-include',str(root/'include/t8_guest_memory.h'),'-I'+str(project/'renderer/switch_videocore/abi')]
switch=root/'switch';switch.mkdir();objects=[]
for name,path in [('backend',project/'renderer/switch_videocore/abi/backend.cpp'),('buffer',root/'src/video_core/buffer_cache/buffer_cache.cpp'),('texture',root/'src/video_core/texture_cache/texture_cache.cpp')]:
 obj=switch/(name+'.o');run([c['cc'],*sw,'-c',path,'-o',obj],'switch-'+name);objects.append(obj)
archive=switch/'lease-objects.a';run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',archive,*objects],'switch-archive')
run(['/usr/bin/python3',project/'scripts/t8b_audit_switch_tls.py',archive,switch/'tls-audit.json','--require-clean'],'switch-tls')
summary=json.loads((root/'summary.json').read_text());summary['switch_objects_tls_clean']=True
(root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
