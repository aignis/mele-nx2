#!/usr/bin/env python3
"""Build OFF (uninstrumented) and ON (video_core CP-thread instrumented) R0 replay NROs."""
import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

DEVKITPRO = Path('/opt/devkitpro')
DEVKITA64 = DEVKITPRO / 'devkitA64'
CC = str(DEVKITA64 / 'bin/aarch64-none-elf-gcc')
CXX = str(DEVKITA64 / 'bin/aarch64-none-elf-g++')
AR = str(DEVKITA64 / 'bin/aarch64-none-elf-ar')
ELF2NRO = str(DEVKITPRO / 'tools/bin/elf2nro')

RUNTIME_OBJECTS = [
    'out/t3567/lift_mutex_failure.o',
    'out/t2309-f3/lift_render_job.o',
    'out/t2309-f3/lift_videocore_bridge.o',
    'out/t2309-f3/lift_videocore_stubs.o',
    'out/t3192-build/lift_sync.o',
    'out/t3192-build/lift_threads.o',
    'out/t3192-build/lift_2c0.o',
    'out/t3192-build/lift_vc_pthread_stack.o',
    'out/t3192-build/lift_terminal_record.o',
    'out/t2309-f3/lift_terminal_exit.o',
    'out/t3264/lift_session.o',
    'out/t2309-f3/lift_log_paths.o',
    'out/t2309-f3/crash_report.o',
    'out/t2309-f3/lift_placeholders.o',
    'out/t2309-f3/lift_fast_libc.o',
    'out/t2309-f3/lift_spin_yield.o',
    'out/t2309-f3/lift_cpu_fault.o',
    'out/t2309-f3/lift_perf.o',
    'out/t2309-f3/lift_hle_platform.o',
    'out/t3602/objects/lift_profile_integration.o',
    'out/t2309-f3/ouncevk_channel_tap.o',
    'out/t3179/t3039_cpu_sample.o',
    'out/t3224/switch/r0v3_capture.o',
    'out/t3179/t3018_profile.o',
    'out/t3216/t3161_joint.o',
    'out/t3615/objects/lift_capture_context.o',
    'out/t3216/lift_capture_exit.o',
    'out/t3179/lift_calibration.o',
    'out/t3179/lift_scene_observe.o',
    'out/t3179/lift_scene_switch.o',
    'out/t3228/t3187_frame.o',
    'out/t3192-build/lift_job_memory.o',
    'out/t3264/lift_autobench.o',
    'out/t3264/lift_off_bench.o',
]

COMMON_INCLUDES = [
    '-I/opt/devkitpro/libounce/include',
    '-I/opt/devkitpro/libnx/include',
    '-I/opt/devkitpro/portlibs/switch2/include',
    '-I/opt/devkitpro/portlibs/switch/include',
]


def run(cmd, env=None):
    subprocess.run(cmd, check=True, env=env)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def prepare_header_overlay(wt: Path, cfg: dict, overlay_dir: Path) -> None:
    for alias, original in cfg.get('renderer_header_aliases', {}).items():
        dest = overlay_dir / alias
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = (wt / original).read_bytes()
        if not dest.exists() or dest.read_bytes() != payload:
            dest.write_bytes(payload)


def compile_videocore_instrumented(wt: Path, cfg: dict, overlay_dir: Path, obj_dir: Path, jobs: int) -> list[Path]:
    obj_dir.mkdir(parents=True, exist_ok=True)
    profile = cfg['profiles']['renderer']
    tasks = []
    for row in cfg['sources']:
        name = row.get('name', '')
        if not (name == 'backend.cpp.o' or name.startswith('src__video_core__')):
            continue
        assert row['status'] == 'tracked', name
        src = wt / row['source']
        assert src.is_file(), src
        template = row.get('flags_template', profile.get('flags_template'))
        flags = [x.replace('{source}', str(wt)).replace('{overlay}', str(overlay_dir)) for x in template]
        flags += [x.replace('{source}', str(wt)) for x in row.get('extra_flags_template', [])]
        flags.append('-finstrument-functions')
        obj = obj_dir / name
        cmd = [CXX, *flags, '-c', str(src), '-o', str(obj)]
        tasks.append((name, cmd, obj))

    assert len(tasks) == 34, f'expected 34 video_core units, got {len(tasks)}'
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futs = {pool.submit(run, cmd): name for name, cmd, _ in tasks}
        for fut in concurrent.futures.as_completed(futs):
            fut.result()
    return [obj for _, _, obj in tasks]


def link_variant(wt: Path, repo: Path, out_dir: Path, fn_obj: Path, vc_archive: Path, r0fn_enabled: int, nro_name: str, env: dict) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    replay_obj = out_dir / 't3784_replay_vc.o'
    run([
        CC, '-D__SWITCH__', '-D__SWITCH2__', '-O2', '-g',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE',
        f'-DR0FN_ENABLED={r0fn_enabled}',
        *COMMON_INCLUDES,
        '-c', str(wt / 'runtime/switch/source/t3784_replay_vc.c'),
        '-o', str(replay_obj),
    ], env=env)

    elf = out_dir / 'replay_vc.elf'
    elf_nx2 = out_dir / 'replay_vc-nx2.elf'
    nro = out_dir / nro_name
    link_cmd = [
        CXX, '-specs=/opt/devkitpro/libnx/switch.specs', '-Wl,--gc-sections', '-g',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE',
        '-Wl,--wrap=svcArbitrateLock', '-Wl,--wrap=pthread_create',
        '-Wl,--wrap=nvIoctl,--wrap=nvIoctl2',
        '-Wl,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func',
        '-Wl,--wrap=exit,--wrap=_exit,--wrap=svcBreak', '-Wl,--wrap=threadWaitForExit',
        str(replay_obj), str(fn_obj),
        *[str(repo / rel) for rel in RUNTIME_OBJECTS],
        str(vc_archive),
        f'-L{repo}/out/121-memory-recovery-prepared/driver/lib',
        '-L/opt/devkitpro/portlibs/switch2/lib',
        '-L/opt/devkitpro/libounce/lib', '-L/opt/devkitpro/libnx/lib', '-L/opt/devkitpro/portlibs/switch/lib',
        '-lkaihen', str(repo / 'out/t2602/driver/lib/libouncevk.a'),
        '-lstdc++', '-lm', '-lnx',
        '-o', str(elf),
    ]
    run(link_cmd, env=env)
    run(['python3', str(wt / 'scripts/patch_replay_libgcc.py'), str(elf), str(elf_nx2)], env=env)
    run([ELF2NRO, str(elf_nx2), str(nro), f'--nacp={repo}/out/t3613/RESTORED/F4.nacp'], env=env)
    run(['python3', str(wt / 'scripts/check_nro.py'), str(nro)], env=env)
    return {
        'nro': str(nro),
        'elf': str(elf_nx2),
        'sha256': sha256_file(nro),
        'bytes': nro.stat().st_size,
        'r0fn_enabled': bool(r0fn_enabled),
    }


def main():
    wt_default = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, default=Path('/mnt/v/masseffect/me1-sw2'))
    ap.add_argument('--worktree', type=Path, default=wt_default)
    ap.add_argument('--out', type=Path, default=Path('/mnt/v/masseffect/me1-sw2/out/t3830'))
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 4)))
    a = ap.parse_args()

    wt = a.worktree.resolve()
    repo = a.repo.resolve()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env['DEVKITPRO'] = str(DEVKITPRO)
    env['DEVKITA64'] = str(DEVKITA64)
    env['PATH'] = f"{DEVKITPRO}/tools/bin:{DEVKITA64}/bin:{env.get('PATH', '')}"

    fn_obj = out / 'fn_profile.o'
    run([
        CXX, '-D__SWITCH__', '-D__SWITCH2__', '-O2', '-g', '-std=gnu++23',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-fno-instrument-functions',
        f'-I{wt}/renderer/base133/layers/01',
        f'-I{wt}/runtime/switch/source',
        *COMMON_INCLUDES,
        '-c', str(wt / 'runtime/switch/source/t2736/fn_profile.cpp'),
        '-o', str(fn_obj),
    ], env=env)

    base_archive = repo / 'out/t3602/libvideocore-t3602.a'
    off_info = link_variant(wt, repo, out / 'off', fn_obj, base_archive, 0, 'T3830-REPLAY-OFF.nro', env)

    cfg = json.loads((wt / 'build/noncorpus/config.json').read_text(encoding='utf-8'))
    overlay_dir = out / 'header-overlay'
    prepare_header_overlay(wt, cfg, overlay_dir)
    inst_objs = compile_videocore_instrumented(wt, cfg, overlay_dir, out / 'on/vc-objects', a.jobs)
    inst_archive = out / 'on/libvideocore-inst.a'
    inst_archive.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base_archive, inst_archive)
    run([AR, 'rD', str(inst_archive), *[str(o) for o in inst_objs]], env=env)

    on_info = link_variant(wt, repo, out / 'on', fn_obj, inst_archive, 1, 'T3830-REPLAY-ON.nro', env)

    manifest = {
        'worktree': str(wt),
        'base_archive': str(base_archive),
        'instrumented_units': [o.name for o in inst_objs],
        'off': off_info,
        'on': on_info,
    }
    (out / 'replay-build.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
