"""devkitA64 audit of the native 1-core composition objects (no link/NRO).
Compiles the runtime sources touched by the composition in two configurations
(cooperative default, ME1_NATIVE_1CORE) with ME1_AUDIO + videocore defines, then
checks forbidden ISA, MRS TPIDR_EL0, TLS access form, and default/opt-in object deltas.
Usage: python3 audit_compose.py <repo> <fresh-out>"""
from pathlib import Path
import subprocess, sys, json, re, hashlib
r = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=False)
s = r / 'runtime/switch/source'; b = r / 'runtime/bare'
prefix = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sources = [('lift_threads', s / 'lift_threads.c', []), ('lift_hle_io', s / 'lift_hle_io.c', ['-fshort-wchar']),
           ('lift_videoout', s / 'lift_videoout.c', []), ('lift_sync', s / 'lift_sync.c', []),
           ('lift_equeue', s / 'lift_equeue.c', []), ('lift_pm4_queue', s / 'lift_pm4_queue.c', []),
           ('lift_render_job', s / 'lift_render_job.c', []), ('lift_videocore_bridge', s / 'lift_videocore_bridge.c', []),
           ('lift_audio_sw2', s / 'lift_audio_sw2.c', []), ('lift_audio_core', s / 'lift_audio_core.c', []),
           ('lift_dispatch', s / 'lift_dispatch.c', []), ('lift_spin_yield', s / 'lift_spin_yield.S', []),
           ('dispatch_guest', b / 'dispatch_guest.S', ['-DLIFT_INDIRECT_CACHE'])]
base = ['-O2', '-g', '-Wall', '-ffunction-sections', '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-D__SWITCH__',
        '-DLIFT_NOLOG', '-DME1_AUDIO', '-DLIFT_VIDEOCORE', '-DLIFT_GFX=1', '-DLIFT_YIELD_QUOTA=4096',
        '-I/opt/devkitpro/libounce/include', '-I/opt/devkitpro/libnx/include', '-I' + str(s), '-I' + str(b),
        # generated import tables (lift_dispatch.c only), same tree as the step2/3 gates
        '-I/home/icasula/e1-t22-native-gate/artifacts/out/codex-imports/final']
rows = []; objs = {}
for cfg, extra in [('cooperative', []), ('native1core', ['-DLIFT_NATIVE_1CORE']), ('native2core', ['-DLIFT_NATIVE_2CORE','-DLIFT_SYNC_CHECKS'])]:
    d = out / cfg; d.mkdir()
    for name, src, flags in sources:
        obj = d / (name + '.o')
        cmd = [prefix + 'gcc'] + base + extra + flags + ['-c', str(src), '-o', str(obj)]
        p = subprocess.run(cmd, capture_output=True, text=True); (d / (name + '-build.log')).write_text(p.stdout + p.stderr)
        if p.returncode:
            rows.append(dict(cfg=cfg, name=name, build='FAIL', log=p.stderr[-1500:])); print(cfg, name, 'BUILD_FAIL', p.stderr[-800:]); continue
        dis = subprocess.check_output([prefix + 'objdump', '-d', '-r', str(obj)], text=True); (d / (name + '.dis')).write_text(dis)
        forbidden = {n: len(re.findall(r'\b' + n + r'\b', dis, re.I)) for n in ['axflag', 'xaflag', 'cntvct_el0', 'gcspr_el0', 'tpidr2_el0']}
        forbidden['mrs_tpidr_el0'] = len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b', dis, re.I))
        tls = dict(tpidrro_el0=len(re.findall(r'tpidrro_el0', dis)), tprel_relocs=len(re.findall(r'R_AARCH64_TLSLE', dis)),
                   adrp_quota=len(re.findall(r'R_AARCH64_ADR_PREL_PG_HI21\s+lift_quota_left', dis)))
        warnings = [l for l in (p.stdout + p.stderr).splitlines() if 'warning:' in l]
        # allocated-section identity (strip debug) for default/opt-in comparison
        stripped = d / (name + '.nodebug.o')
        subprocess.run([prefix + 'objcopy', '--strip-debug', str(obj), str(stripped)], check=True)
        objs.setdefault(name, {})[cfg] = hashlib.sha256(stripped.read_bytes()).hexdigest()
        rows.append(dict(cfg=cfg, name=name, build='PASS', source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                         object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(), forbidden=forbidden, tls=tls,
                         warnings=len(warnings), command=cmd))
        print(cfg, name, 'FORBIDDEN' if any(forbidden.values()) else 'clean', forbidden['mrs_tpidr_el0'], tls, 'warnings', len(warnings), flush=True)
delta = {n: ('IDENTICAL' if v.get('cooperative') == v.get('native1core') else 'DIFFERS') for n, v in objs.items()}
print('default_vs_optin', delta)
(out / 'manifest.json').write_text(json.dumps(dict(rows=rows, default_vs_optin=delta, configurations=['cooperative','native1core','native2core+checks']), indent=2) + '\n')
bad = any(x.get('build') != 'PASS' or any(x['forbidden'].values()) or x['tls']['adrp_quota'] for x in rows)
print('AUDIT', 'FAIL' if bad else 'PASS'); sys.exit(1 if bad else 0)
