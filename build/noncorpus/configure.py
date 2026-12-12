"""Prepare source-based incremental Ninja graph; no corpus generation or task objects."""
import argparse, hashlib, io, json, os, shlex, shutil, subprocess, sys, tarfile
from pathlib import Path

import object_cache

SHADER_CACHE_MANUAL_VER = "v1"
SHADER_CACHE_INPUT_FILES = (
    'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_serialization.cpp',
    'renderer/base133/layers/01/t8_cache_io.h',
    'renderer/base133/layers/01/t8_cache_identity.h',
)
SHADER_CACHE_KEY_SOURCES = {
    'renderer/base133/layers/01/backend.cpp',
    'renderer/base133/base/platform.cpp',
    'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_serialization.cpp',
    'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_cache.cpp',
    'renderer/base133/base/video_core/cache_storage.cpp',
}

def compute_shader_cache_key(source_root, manual_ver=SHADER_CACHE_MANUAL_VER):
    """Compute sc-<manual_ver>-<hash12> from shader_recompiler and cache serialization headers."""
    root = Path(source_root)
    recompiler_dir = root / 'renderer/base133/base/shader_recompiler'
    assert recompiler_dir.is_dir(), f'missing shader_recompiler dir: {recompiler_dir}'
    rel_paths = {
        p.relative_to(root).as_posix()
        for p in recompiler_dir.rglob('*')
        if p.is_file() and p.suffix in ('.cpp', '.h')
    }
    for rel in SHADER_CACHE_INPUT_FILES:
        assert (root / rel).is_file(), f'missing shader cache input: {root / rel}'
        rel_paths.add(rel)
    digest = hashlib.sha256()
    digest.update(f'manual:{manual_ver}\0'.encode('utf-8'))
    for rel in sorted(rel_paths):
        digest.update(rel.encode('utf-8'))
        digest.update(b'\0')
        digest.update((root / rel).read_bytes())
        digest.update(b'\0')
    return f'sc-{manual_ver}-{digest.hexdigest()[:12]}'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
RENDERER_TIERS = ('layers/01', 'layers/02', 'layers/03', 'layers/04', 'layers/05', 'layers/06', 'layers/08', 'layers/09', 'base', 'fallback-f952')
def header_shadowed(source_root, git_path):
    prefix = 'renderer/base133/'
    if not git_path.startswith(prefix): return False
    rest = git_path[len(prefix):]
    for idx, tier in enumerate(RENDERER_TIERS):
        if rest.startswith(tier + '/'):
            rel = rest[len(tier) + 1:]
            return any((source_root / prefix / higher / rel).exists() for higher in RENDERER_TIERS[:idx])
    return False
def read(p): return json.loads(Path(p).read_text())
def save(p, x): Path(p).write_text(json.dumps(x, indent=2)+'\n')
def esc(s): return str(s).replace('$', '$$').replace(' ', '$ ').replace(':', '$:')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, default=Path('/mnt/v/masseffect/me1-sw2'))
    ap.add_argument('--commit', default='integration/me1')
    ap.add_argument('--build', type=Path, required=True)
    ap.add_argument('--evidence', type=Path, required=True)
    ap.add_argument('--prepare', action='store_true')
    ap.add_argument('--overlap-diagnostic', action='store_true')
    ap.add_argument('--present-trace', action='store_true',
                    help='Add -DLIFT_PRESENT_TRACE=1 only to lift_videoout.c, '
                         'lift_async_present.c, tile_manager.cpp, runtime_lift.c and backend.cpp')
    ap.add_argument('--early-flip', action='store_true',
                    help='Add -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=1 only to lift_videoout.c')
    ap.add_argument('--draw-pipe', action='store_true',
                    help='Add -DT8_DRAW_PIPE=1 only to the 6 TUs that include vk_rasterizer.h')
    ap.add_argument('--fixed-cores', dest='fixed_cores', action='store_true', default=True,
                    help='Add -DLIFT_EXPERIMENT_FIXED_CORES=1 only to lift_threads.c, '
                         'lift_2c0.c and runtime_lift.c (default: ON)')
    ap.add_argument('--no-fixed-cores', dest='fixed_cores', action='store_false',
                    help='Disable -DLIFT_EXPERIMENT_FIXED_CORES=1')
    ap.add_argument('--cp-prof', choices=['on', 'off'], default='off',
                    help='Enable T8::CpProf; the -DT8_CP_PROF_DEFAULT=1 flag is local '
                         'to backend.cpp.o, the only unit that reads it (default: off; '
                         'the --variant cp-prof batch enables it explicitly)')
    ap.add_argument('--variant', choices=['control', 'async', 'async-mw', 'no-shader-import', 'diag-main-cpu', 'diag-f2', 'cp-prof', 'fixed-cores', 'bb-futex', 'region-mgr-lockfree', 'slot-vector-chunked', 'texcache-opt', 'fast-guest-ctx', 'draw-pipe-coherence', 'draw-pipe-eos', 'draw-pipe-eos-coherence', 'memcpy-coalesce', 'diag-memcpy-hist', 'eos-coherence-memcpy', 'inval-diag', 'inval-q4096', 'inval-q16384', 'tiler-pcache', 'late-pipelines', 'earlyflip-trace3', 'earlyflip-trace4', 'earlyflip-deferred', 'earlyflip-deferred-notrace', 'occl-hidden', 'occl-query', 'base-limpia', 'occl-upstream', 'ctrl-occl-upstream', 'ctrl-occl-nodrawpipe', 'occl-async', 'occl-noasync'], default='control')
    ap.add_argument('--object-cache-dir', type=Path)
    ap.add_argument('--no-object-cache', action='store_true')
    a = ap.parse_args()
    cfgpath = Path(__file__).with_name('config.json'); cfg = read(cfgpath)
    b = a.build.resolve(); e = a.evidence.resolve(); root = a.repo.resolve()
    assert any(b.is_relative_to(p) for p in [Path('/tmp/me1-build'), Path('/home/icasula/me1-build')]), 'isolated WSL build root required'
    b.mkdir(parents=True, exist_ok=True); e.mkdir(parents=True, exist_ok=True)
    git = ['git', '--git-dir='+str(root/'.git')]
    commit = subprocess.check_output(git+['rev-parse', a.commit], text=True).strip()
    s = b/'source'; pin = b/'source-commit.json'
    if pin.exists():
        previous = read(pin)['commit']
        if previous != commit:
            changes = subprocess.check_output(git+['diff', '--name-status', '--no-renames', previous, commit, '--', 'runtime', 'renderer', 'scripts', 'third_party', 'build/noncorpus'], text=True)
            updated = []
            for line in changes.splitlines():
                status, name = line.split('\t')
                target = s/name
                assert target.resolve().is_relative_to(s.resolve()), name
                if status == 'D':
                    target.unlink(missing_ok=True)
                else:
                    updated.append(name)
            if updated:
                with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(git+['archive', commit, '--', *updated]))) as archive:
                    archive.extractall(s, filter='data')
            save(pin, dict(commit=commit, previous=previous))
    else:
        assert not s.exists(), 'unidentified snapshot'
        with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(git+['archive', commit, 'runtime', 'renderer', 'scripts', 'third_party', 'build/noncorpus']))) as archive:
            archive.extractall(s, filter='data')
        save(pin, dict(commit=commit))
    # Configuration belongs to the declared source commit, not the live checkout.
    cfgpath = s/'build/noncorpus/config.json'; cfg = read(cfgpath)
    for path, digest in cfg.get('pins', {}).items():
        assert sha(s/path) == digest, ('selected input pin mismatch', path)
    for pin_name in ('external-pins.json', 'renderer-header-pins.json', 'selected-header-pins.json', 'fallback-pins.json'):
        external_pins = s/'build/noncorpus'/pin_name
        if external_pins.exists():
            for item in read(external_pins)['files']:
                assert sha(s/item['path']) == item['sha256'], ('external import pin mismatch', item['path'])
    overlay = b/'header-overlay'; aliases = []
    for alias, original in cfg.get('renderer_header_aliases', {}).items():
        dest = overlay/alias; dest.parent.mkdir(parents=True, exist_ok=True)
        payload = (s/original).read_bytes()
        if not dest.exists() or dest.read_bytes() != payload: dest.write_bytes(payload)
        aliases.append((original, dest))
    problems = list(cfg['unresolved']); seen = set(); units = []
    cache_dir = None if a.no_object_cache else (a.object_cache_dir.resolve() if a.object_cache_dir else object_cache.default_object_cache_dir(b))
    content_cache = {}
    def content(path):
        path = Path(path); info = path.stat(); key = (str(path), info.st_size, info.st_mtime_ns)
        if key not in content_cache: content_cache[key] = sha(path)
        return content_cache[key]
    compiler_sha_cache = {}
    def compiler_sha(comp):
        if comp not in compiler_sha_cache:
            resolved = shutil.which(comp) or comp
            compiler_sha_cache[comp] = content(os.path.realpath(resolved))
        return compiler_sha_cache[comp]
    overlap_diag = a.overlap_diagnostic or a.variant == 'async-mw'
    overlap_files = ['lift_async_present.c', 'lift_videoout.c', 'lift_videocore_bridge.c', 'backend.cpp', 'sw_libc_shims125.c', 'lift_profile_integration.c', 'lift_equeue.c']
    shader_cache_key = compute_shader_cache_key(s)
    draw_pipe_sources = {
        'renderer/base133/base/video_core/page_manager.cpp',
        'renderer/base133/layers/01/backend.cpp',
        'renderer/base133/layers/01/buffer_cache.cpp',
        'renderer/base133/layers/01/vk_rasterizer.cpp',
        'renderer/base133/layers/01/vk_shader_hle.cpp',
        'renderer/base133/layers/09/liverpool.cpp',
    }
    draw_pipe_eos_sources = {
        'renderer/base133/layers/01/vk_rasterizer.cpp',
        'renderer/base133/layers/09/liverpool.cpp',
    }
    draw_pipe_coherence_sources = {
        'renderer/base133/layers/01/buffer_cache.cpp',
        'renderer/base133/layers/01/vk_rasterizer.cpp',
    }
    memcpy_coalesce_sources = {
        'runtime/bare/gnm/gnm_driver.c',
        'runtime/switch/source/lift_async_present.c',
        'runtime/switch/source/lift_dispatch.c',
        'runtime/switch/source/lift_fast_libc.c',
        'runtime/switch/source/lift_heap.c',
        'runtime/switch/source/lift_videocore_bridge.c',
        'runtime/switch/source/lift_videoout.c',
        'runtime/switch/source/sw_libc_shims125.c',
    }
    diag_memcpy_hist_sources = {
        'runtime/switch/source/lift_dispatch.c',
        'runtime/switch/source/lift_fast_libc.c',
    }
    slot_vector_chunked_sources = {
        'renderer/base133/base/shader_recompiler/backend/spirv/spirv_emit_context.cpp',
        'renderer/base133/base/shader_recompiler/ir/passes/shader_info_collection_pass.cpp',
        'renderer/base133/base/video_core/page_manager.cpp',
        'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_cache.cpp',
        'renderer/base133/base/video_core/texture_cache/blit_helper.cpp',
        'renderer/base133/base/video_core/texture_cache/image_info.cpp',
        'renderer/base133/layers/01/backend.cpp',
        'renderer/base133/layers/01/buffer_cache.cpp',
        'renderer/base133/layers/01/fault_manager.cpp',
        'renderer/base133/layers/01/image_view.cpp',
        'renderer/base133/layers/01/texture_cache.cpp',
        'renderer/base133/layers/01/tile_manager.cpp',
        'renderer/base133/layers/01/vk_rasterizer.cpp',
        'renderer/base133/layers/01/vk_shader_hle.cpp',
        'renderer/base133/layers/09/liverpool.cpp',
        'renderer/base133/layers/10/image.cpp',
    }
    texcache_opt_sources = {
        'renderer/base133/base/video_core/amdgpu/pixel_format.cpp',
        'renderer/base133/base/video_core/amdgpu/tiling.cpp',
        'renderer/base133/base/video_core/page_manager.cpp',
        'renderer/base133/base/video_core/renderer_vulkan/liverpool_to_vk.cpp',
        'renderer/base133/base/video_core/texture_cache/blit_helper.cpp',
        'renderer/base133/base/video_core/texture_cache/image_info.cpp',
        'renderer/base133/layers/01/backend.cpp',
        'renderer/base133/layers/01/buffer_cache.cpp',
        'renderer/base133/layers/01/image_view.cpp',
        'renderer/base133/layers/01/texture_cache.cpp',
        'renderer/base133/layers/01/tile_manager.cpp',
        'renderer/base133/layers/01/vk_rasterizer.cpp',
        'renderer/base133/layers/01/vk_shader_hle.cpp',
        'renderer/base133/layers/09/liverpool.cpp',
        'renderer/base133/layers/10/image.cpp',
    }
    for row in cfg['sources']:
        source = row['source']
        if row['status'] != 'tracked':
            problems.append(dict(source=source, reason=row['reason'])); continue
        path = Path(source)
        assert not path.is_absolute() and '..' not in path.parts
        assert source not in seen, ('duplicate source', source)
        seen.add(source)
        if not (s/path).is_file():
            problems.append(dict(source=source, reason='missing in pinned integration commit')); continue
        clean_base = a.variant in ('base-limpia', 'occl-upstream')
        async_unit = a.variant in ('async', 'async-mw') and row.get('name') == 'lift_async_present_off.o'
        async_off_unit = (clean_base or a.variant == 'occl-noasync') and row.get('name') == 'lift_async_present_off.o'
        no_shader_import_unit = a.variant == 'no-shader-import' and row.get('name') == 'src__video_core__cache_storage.cpp.o'
        diag_f2_variant = a.variant == 'diag-f2'
        diag_main_cpu_unit = a.variant in ('diag-main-cpu', 'async-mw', 'diag-f2', 'diag-memcpy-hist') and path.name in ['lift_dispatch.c', 'sw_trampoline.S', 'lift_nro_io.c', 'lift_session.c', 'sw_libc_shims125.c']
        pc_sampler_unit = diag_f2_variant and path.name == 'runtime_lift.c'
        earlyflip_trace_variant = a.variant in ('earlyflip-trace3', 'earlyflip-trace4')
        earlyflip_deferred_variant = a.variant in ('earlyflip-deferred', 'earlyflip-deferred-notrace')
        earlyflip_trace3_pc_sampler_unit = earlyflip_trace_variant and path.name == 'runtime_lift.c'
        diag_f2_unit = diag_f2_variant and (diag_main_cpu_unit or pc_sampler_unit)
        present_trace_enabled = a.present_trace or earlyflip_trace_variant or a.variant == 'earlyflip-deferred'
        early_flip_enabled = a.early_flip or earlyflip_trace_variant or earlyflip_deferred_variant
        present_trace_unit = present_trace_enabled and path.name in ['lift_videoout.c', 'lift_async_present.c', 'tile_manager.cpp', 'runtime_lift.c', 'backend.cpp']
        early_flip_unit = early_flip_enabled and path.name == 'lift_videoout.c'
        earlyflip_deferred_unit = earlyflip_deferred_variant and path.name == 'lift_videoout.c'
        draw_pipe_unit = (a.draw_pipe and not clean_base and a.variant not in ('occl-async', 'occl-noasync')) and source in draw_pipe_sources
        draw_pipe_coherence_unit = a.variant in ('draw-pipe-coherence', 'draw-pipe-eos-coherence', 'eos-coherence-memcpy') and source in draw_pipe_coherence_sources
        draw_pipe_eos_unit = a.variant in ('draw-pipe-eos', 'draw-pipe-eos-coherence', 'eos-coherence-memcpy') and source in draw_pipe_eos_sources
        memcpy_coalesce_unit = a.variant in ('memcpy-coalesce', 'eos-coherence-memcpy') and source in memcpy_coalesce_sources
        diag_memcpy_hist_unit = a.variant == 'diag-memcpy-hist' and source in diag_memcpy_hist_sources
        async_mw_unit = a.variant == 'async-mw' and (async_unit or diag_main_cpu_unit or path.name in overlap_files)
        cp_prof_variant = a.variant == 'cp-prof'
        cp_prof_unit = (a.cp_prof == 'on' or cp_prof_variant) and row.get('name') == 'backend.cpp.o'
        fixed_cores_enabled = (a.fixed_cores or a.variant == 'fixed-cores') and not clean_base and a.variant != 'occl-async'
        fixed_cores_unit = fixed_cores_enabled and path.name in ['lift_threads.c', 'lift_2c0.c', 'runtime_lift.c']
        bb_futex_unit = a.variant == 'bb-futex' and path.name == 'sw_libc_shims125.c'
        region_mgr_lockfree_unit = a.variant == 'region-mgr-lockfree' and row.get('name') == 'src__video_core__buffer_cache__buffer_cache.cpp.o'
        slot_vector_chunked_unit = a.variant in ('slot-vector-chunked', 'texcache-opt') and source in slot_vector_chunked_sources
        texcache_opt_unit = a.variant == 'texcache-opt' and source in texcache_opt_sources
        fast_guest_ctx_unit = a.variant == 'fast-guest-ctx' and path.name in ['dispatch_guest.S', 'guest_call.S', 'threads.S', 'sw_trampoline.S']
        inval_diag_unit = a.variant in ('inval-diag', 'inval-q4096') and row.get('name') == 'backend.cpp.o'
        inval_q16384_unit = a.variant == 'inval-q16384' and row.get('name') == 'backend.cpp.o'
        tiler_pcache_unit = a.variant == 'tiler-pcache' and row.get('name') in ('src__video_core__texture_cache__tile_manager.cpp.o', 'src__video_core__texture_cache__blit_helper.cpp.o')
        late_pipelines_unit = a.variant == 'late-pipelines' and row.get('name') == 'src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o'
        occl_hidden_unit = a.variant == 'occl-hidden' and row.get('name') == 'src__video_core__amdgpu__liverpool.cpp.o'
        occl_query_unit = a.variant == 'occl-query' and row.get('name') in (
            'src__video_core__amdgpu__liverpool.cpp.o',
            'src__video_core__renderer_vulkan__vk_scheduler.cpp.o',
            'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o',
            'src__video_core__renderer_vulkan__t8_occlusion_query.cpp.o',
            'backend.cpp.o',
        )
        inval_qlarge_off_unit = (clean_base or a.variant == 'occl-async') and row.get('name') == 'backend.cpp.o'
        occl_upstream_unit = a.variant in ('occl-upstream', 'ctrl-occl-upstream', 'ctrl-occl-nodrawpipe', 'occl-async', 'occl-noasync') and row.get('name') in (
            'src__video_core__renderer_vulkan__vk_instance.cpp.o',
            'src__video_core__renderer_vulkan__vk_scheduler.cpp.o',
            'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o',
            'src__video_core__amdgpu__liverpool.cpp.o',
            'src__video_core__renderer_vulkan__vk_occlusion.cpp.o',
            'backend.cpp.o',
        )
        unit_name = 'lift_async_present_on.o' if async_unit else row.get('name', path.name)
        suffix = '#async-mw' if async_mw_unit else ('#diag-f2' if diag_f2_unit else ('#' + a.variant if (earlyflip_trace_variant or earlyflip_deferred_variant) and (present_trace_unit or early_flip_unit or earlyflip_trace3_pc_sampler_unit) else ('#diag-memcpy-hist' if diag_memcpy_hist_unit else ('#async' if async_unit else ('#async-off' if async_off_unit else ('#no-shader-import' if no_shader_import_unit else ('#diag-main-cpu' if diag_main_cpu_unit else ('#cp-prof' if cp_prof_variant and cp_prof_unit else ('#fixed-cores' if fixed_cores_unit else ('#bb-futex' if bb_futex_unit else ('#region-mgr-lockfree' if region_mgr_lockfree_unit else ('#texcache-opt' if texcache_opt_unit else ('#slot-vector-chunked' if slot_vector_chunked_unit else ('#fast-guest-ctx' if fast_guest_ctx_unit else ('#draw-pipe-coherence' if a.variant == 'draw-pipe-coherence' and draw_pipe_coherence_unit else ('#draw-pipe-eos-coherence' if draw_pipe_coherence_unit else ('#draw-pipe-eos' if draw_pipe_eos_unit else ('#memcpy-coalesce' if memcpy_coalesce_unit else ('#inval-diag' if inval_diag_unit else ('#inval-q16384' if inval_q16384_unit else ('#tiler-pcache' if tiler_pcache_unit else ('#late-pipelines' if late_pipelines_unit else ('#occl-hidden' if occl_hidden_unit else ('#occl-query' if occl_query_unit else ('#occl-upstream' if occl_upstream_unit else ('#base-limpia' if inval_qlarge_off_unit else ''))))))))))))))))))))))))))
        object_key = source + suffix
        obj = b/'objects'/(hashlib.sha256(object_key.encode()).hexdigest()[:16]+'.o')
        obj.parent.mkdir(exist_ok=True); dep = obj.with_suffix('.d'); receipt = obj.with_suffix('.receipt.json')
        profile = cfg['profiles'][row['profile']]
        language = 'cxx' if path.suffix in ['.cpp', '.cc', '.cxx'] else 'c'
        compiler = cfg['toolchain']+('g++' if language == 'cxx' else 'gcc')
        flags = cfg['common']+profile['flags']+(profile[language] if path.suffix not in ['.s', '.S'] else [])
        flags += row.get('flags', [])
        flags += ['-I'+str(s/p) for p in cfg['includes']]+['-I'+p for p in cfg['sdk_includes']]
        if source.endswith('nro_filelist.S'):
            flags += ['-Wa,-I'+str(s/'runtime/switch/frozen_aux')]
        template = row.get('flags_template', profile.get('flags_template'))
        if template is not None:
            flags = [x.replace('{source}', str(s)).replace('{overlay}', str(overlay)) for x in template]
            if 'reference_source_sha256' in row:
                assert sha(s/path) == row['reference_source_sha256'], ('external source differs from selected inventory', source)
        flags += [x.replace('{source}', str(s)) for x in row.get('extra_flags_template', [])]
        if overlap_diag and path.name in overlap_files:
            flags += ['-DLIFT_DIAG_OVERLAP=1']
        assert not any(x.startswith('-flto') for x in flags), 'LTO prohibited in phase 1'
        if async_unit:
            flags = [f for f in flags if not f.startswith('-DLIFT_EXPERIMENT_ASYNC_PRESENT=')]
            flags.append('-DLIFT_EXPERIMENT_ASYNC_PRESENT=1')
        if async_off_unit:
            flags = [f for f in flags if not f.startswith('-DLIFT_EXPERIMENT_ASYNC_PRESENT=')]
            flags.append('-DLIFT_EXPERIMENT_ASYNC_PRESENT=0')
        if no_shader_import_unit:
            flags.append('-DME1_DISABLE_SHADER_IMPORT=1')
        if diag_main_cpu_unit:
            flags.append('-DLIFT_DIAG_MAIN_CPU=1')
        if pc_sampler_unit:
            flags.extend(['-DLIFT_DIAG_MAIN_CPU=1', '-DLIFT_PC_SAMPLER=1'])
        if earlyflip_trace3_pc_sampler_unit:
            flags.append('-DLIFT_PC_SAMPLER=1')
        if present_trace_unit:
            flags.append('-DLIFT_PRESENT_TRACE=1')
        if early_flip_unit:
            flags.append('-DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=1')
        if earlyflip_deferred_unit:
            flags.append('-DLIFT_EXPERIMENT_EARLY_FLIP_DEFERRED=1')
        if draw_pipe_unit:
            flags.append('-DT8_DRAW_PIPE=1')
        if draw_pipe_eos_unit:
            flags.append('-DT8_DRAW_PIPE_EOS=1')
        if draw_pipe_coherence_unit:
            flags.append('-DT8_DRAW_PIPE_COHERENCE=1')
        if memcpy_coalesce_unit:
            flags.append('-DLIFT_VC_INVAL_TLS_COALESCE=1')
        if diag_memcpy_hist_unit:
            flags.append('-DLIFT_DIAG_MEMCPY_HIST=1')
        if cp_prof_unit:
            flags.append('-DT8_CP_PROF_DEFAULT=1')
        if fixed_cores_unit:
            flags.append('-DLIFT_EXPERIMENT_FIXED_CORES=1')
        if source in SHADER_CACHE_KEY_SOURCES:
            flags.append(f'-DT8_SHADER_CACHE_KEY="{shader_cache_key}"')
        if bb_futex_unit:
            flags.append('-DLIFT_EXPERIMENT_BB_FUTEX=1')
        if region_mgr_lockfree_unit:
            flags.append('-DT8_REGION_MGR_LOCKFREE=1')
        if slot_vector_chunked_unit:
            flags.append('-DT8_SLOT_VECTOR_CHUNKED=1')
        if texcache_opt_unit:
            flags.append('-DT8_TEXCACHE_OPT=1')
        if fast_guest_ctx_unit:
            flags.append('-DLIFT_EXPERIMENT_FAST_GUEST_CTX=1')
        if inval_diag_unit:
            flags.append('-DT8_INVAL_DIAG=1')
        if inval_q16384_unit:
            flags.extend(['-DT8_INVAL_QUEUE_CAP=16384', '-DT8_INVAL_DIAG=1'])
        if tiler_pcache_unit:
            flags.append('-DT8_TILER_PCACHE=1')
        if late_pipelines_unit:
            flags.append('-DT8_LATE_PIPELINES=1')
        if occl_hidden_unit:
            flags.append('-DT8_OCCL_HIDDEN=1')
        if occl_query_unit:
            flags.append('-DT8_OCCLUSION_QUERY=1')
        if inval_qlarge_off_unit:
            flags.append('-DT8_INVAL_QUEUE_LARGE=0')
        if occl_upstream_unit:
            flags.append('-DT8_OCCL_UPSTREAM=1')
        command = [compiler, *flags, '-MMD', '-MP', '-MF', str(dep), '-c', str(s/path), '-o', str(obj)]
        wrapper = s/'scripts/t1987/compile_with_receipt.py'
        invoke = [sys.executable, str(wrapper), '--object', str(obj), '--output-receipt', str(receipt), '--source-repo', str(root), '--source-commit', commit, '--source', source+'='+str(s/path), '--depfile', str(dep), '--depfile-repo-root', str(s), '--', *command]
        dependencies = []
        if row['profile'] == 'renderer':
            split = invoke.index('--')
            for original, dest in aliases:
                invoke[split:split] = ['--header', original+'='+str(dest)]
                split += 2; dependencies.append(str(dest))
        if row.get('transform'):
            generated = b/'generated'/path.name
            generated.parent.mkdir(exist_ok=True)
            script = s/'build/noncorpus/transform.py'
            spec = dict(name=row['transform'], script=dict(git_path='build/noncorpus/transform.py', local_path=str(script)), inputs=[dict(git_path=source, local_path=str(s/path))], outputs=[str(generated)], command=[sys.executable, str(script), row['transform'], str(s/path), str(generated)])
            for name in row.get('transform_inputs', []):
                spec['inputs'].append(dict(git_path=name, local_path=str(s/name)))
            specpath = b/'generated'/(path.name+'.transform.json')
            save(specpath, spec)
            command[command.index(str(s/path))] = str(generated)
            split = invoke.index('--'); invoke = invoke[:split]+['--generated-source', str(generated), '--transform-spec', str(specpath)]+['--', *command]
            dependencies = [str(script), str(specpath)]
            dependencies += [str(s/name) for name in row.get('transform_inputs', [])]
        if source.endswith('nro_filelist.S'):
            filelist = 'runtime/switch/frozen_aux/filelist.txt'
            split = invoke.index('--'); invoke[split:split] = ['--header', filelist+'='+str(s/filelist)]
            dependencies.append(str(s/filelist))
        compiled_commit = commit; reused = False
        src_sha = content(s/path)
        norm_cmd = object_cache.normalize_command(command, b)
        bucket = object_cache.cache_bucket(object_key, norm_cmd, src_sha, compiler_sha(compiler))
        t_cmds = [spec['command']] if row.get('transform') else []
        previous_receipt = None
        if receipt.exists() and obj.exists():
            try:
                cand = read(receipt)
            except (OSError, ValueError):
                cand = None
            if cand and object_cache.validate_receipt(
                cand, obj, command, b, commit=commit, header_shadowed_fn=header_shadowed, digest_fn=content, transform_cmds=t_cmds
            ):
                previous_receipt = cand
        if previous_receipt is None and cache_dir:
            previous_receipt = object_cache.restore_cached_object(
                cache_dir, bucket, obj, receipt, command, b, commit=commit, header_shadowed_fn=header_shadowed, digest_fn=content, transform_cmds=t_cmds
            )
        if previous_receipt is not None:
            compiled_commit = previous_receipt['sources'][0]['commit']
            invoke[invoke.index('--source-commit')+1] = compiled_commit
            reused = True
        units.append(dict(variable_object=diag_main_cpu_unit or pc_sampler_unit or earlyflip_trace3_pc_sampler_unit or diag_memcpy_hist_unit or path.name in overlap_files, name=unit_name, source=source, source_sha256=src_sha, object=str(obj), depfile=str(dep), receipt=str(receipt), cache_bucket=bucket, transform_commands=t_cmds, command=command, invoke=invoke, dependencies=dependencies, compiled_source_commit=compiled_commit, reused_source_equivalent=reused, source_equivalent_to_commit=commit))
    clean_base = a.variant in ('base-limpia', 'occl-upstream')
    variant = dict(cfg['variant'], overlap_diagnostic=overlap_diag, diagnostic='ON' if a.variant in ('diag-main-cpu', 'diag-f2', 'diag-memcpy-hist') or overlap_diag else cfg['variant']['diagnostic'], name=a.variant, async_present='OFF' if (clean_base or a.variant == 'occl-noasync') else 'ON', shader_import='OFF' if a.variant == 'no-shader-import' else 'ON', present_trace='ON' if (a.present_trace or a.variant in ('earlyflip-trace3', 'earlyflip-trace4', 'earlyflip-deferred')) else 'OFF', early_flip='ON' if (a.early_flip or a.variant in ('earlyflip-trace3', 'earlyflip-trace4', 'earlyflip-deferred', 'earlyflip-deferred-notrace')) else 'OFF', draw_pipe='ON' if (a.draw_pipe and not clean_base and a.variant not in ('occl-async', 'occl-noasync', 'ctrl-occl-nodrawpipe')) else 'OFF', draw_pipe_eos='ON' if a.variant in ('draw-pipe-eos', 'draw-pipe-eos-coherence', 'eos-coherence-memcpy') else 'OFF', draw_pipe_coherence='ON' if a.variant in ('draw-pipe-coherence', 'draw-pipe-eos-coherence', 'eos-coherence-memcpy') else 'OFF', memcpy_coalesce='ON' if a.variant in ('memcpy-coalesce', 'eos-coherence-memcpy') else 'OFF', diag_memcpy_hist='ON' if a.variant == 'diag-memcpy-hist' else 'OFF', fixed_cores='ON' if ((a.fixed_cores or a.variant == 'fixed-cores') and not clean_base and a.variant != 'occl-async') else 'OFF', bb_futex='ON' if a.variant == 'bb-futex' else 'OFF', region_mgr_lockfree='ON' if a.variant == 'region-mgr-lockfree' else 'OFF', slot_vector_chunked='ON' if a.variant in ('slot-vector-chunked', 'texcache-opt') else 'OFF', texcache_opt='ON' if a.variant == 'texcache-opt' else 'OFF', fast_guest_ctx='ON' if a.variant == 'fast-guest-ctx' else 'OFF', inval_diag='ON' if a.variant in ('inval-diag', 'inval-q4096', 'inval-q16384') else 'OFF', inval_q4096='OFF' if (clean_base or a.variant == 'occl-async') else 'ON', inval_q16384='ON' if a.variant == 'inval-q16384' else 'OFF', tiler_pcache='ON' if a.variant == 'tiler-pcache' else 'OFF', late_pipelines='ON' if a.variant == 'late-pipelines' else 'OFF', earlyflip_trace3='ON' if a.variant == 'earlyflip-trace3' else 'OFF', earlyflip_trace4='ON' if a.variant == 'earlyflip-trace4' else 'OFF', earlyflip_deferred='ON' if a.variant in ('earlyflip-deferred', 'earlyflip-deferred-notrace') else 'OFF', pc_sampler='ON' if (a.variant in ('diag-f2', 'earlyflip-trace3', 'earlyflip-trace4')) else 'OFF', occl_upstream='ON' if a.variant in ('occl-upstream', 'ctrl-occl-upstream', 'ctrl-occl-nodrawpipe', 'occl-async', 'occl-noasync') else 'OFF')
    manifest = dict(source_commit=commit, config_sha256=sha(cfgpath), reference_sha256=cfg['reference_nro_sha256'], variant=variant, link_role_map={'lift_async_present_off.o': 'lift_async_present_on.o'} if a.variant in ('async', 'async-mw') else {}, units=units, blockers=problems, complete=False, required_symbols=cfg['required_symbols'], corpus_regenerated=False, historical_objects_selected=False)
    save(e/'configured-inputs.json', manifest)
    graph = ['ninja_required_version = 1.10', 'rule compile', '  command = $cmd', '  depfile = $dep', '  deps = gcc', '  description = COMPILE $in', 'rule incomplete', '  command = python3 -c '+shlex.quote('raise SystemExit("source/link contract incomplete; see configured-inputs.json")')]
    outputs = []
    for u in units:
        outputs.append(esc(u['object']))
        graph += ['build '+esc(u['object'])+' | '+esc(u['receipt'])+': compile '+esc(s/u['source'])+' | '+esc(s/'scripts/t1987/compile_with_receipt.py')+' '+ ' '.join(esc(p) for p in u['dependencies']), '  dep = '+esc(u['depfile']), '  cmd = '+shlex.join(u['invoke']).replace('$', '$$')]
    graph += ['build compiled: phony '+' '.join(outputs), 'build control: incomplete', 'default control']
    content = '\n'.join(graph)+'\n'; ninja = b/'build.ninja'
    if not ninja.exists() or ninja.read_text() != content: ninja.write_text(content)
    print(json.dumps(dict(commit=commit, tracked_compile_units=len(units), blockers=len(problems), graph=str(ninja), complete=False)))
    if not a.prepare: raise SystemExit('Refusing build: source/configuration/link contracts remain incomplete')

if __name__ == '__main__': main()
