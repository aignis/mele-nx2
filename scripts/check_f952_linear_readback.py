"""Compile only against a caller-supplied f952 CMake tree; no build-tree mutation."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

REVISION = 'f952ac205b8b31f52e47c37a15e0b22b9558f2aa'

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', '-C', str(a.source), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != REVISION:
        raise RuntimeError('wrong upstream revision')
    database = a.build / 'compile_commands.json'
    entry = next(e for e in json.loads(database.read_text())
                 if e['file'].replace('\\', '/').endswith('/texture_cache/image.cpp'))
    # Keep the actual f952 include/feature closure; replace just compile outputs/input.
    command = entry['command']
    compiler = re.match(r'"([^"]+)"', command).group(1).replace('\\\\', '\\')
    flags = command[command.index('"', 1) + 1:]
    flags = re.sub(r'\s/Fo\S+', '', flags)
    flags = re.sub(r'\s/Fd\S+', '', flags)
    flags = re.sub(r'\s-c\s+.*$', '', flags)
    flags = re.sub(r'\s/c\s+.*$', '', flags)
    probe = out / 'readback_probe.cpp'
    header = root / 'renderer/offscreen/f952_linear_readback.h'
    probe.write_text('#include "' + header.as_posix() + '"\n'
                     'auto* checked_readback = &E3::ReadLinearRgba8;\n', encoding='utf-8')
    obj = out / 'readback_probe.obj'
    rsp = out / 'compile.rsp'
    rsp.write_text(flags + f' /c "{probe}" /Fo"{obj}"', encoding='utf-8')
    cmd = [compiler, '@' + str(rsp)]
    run = subprocess.run(cmd, cwd=entry['directory'], capture_output=True, text=True)
    (out / 'compile.log').write_text(run.stdout + run.stderr, encoding='utf-8')
    paths = [Path(__file__), header, probe, rsp, database,
             a.source/'src/video_core/texture_cache/image.cpp',
             a.source/'src/video_core/texture_cache/image.h',
             a.source/'src/video_core/renderer_vulkan/vk_scheduler.cpp',
             a.source/'src/video_core/renderer_vulkan/vk_rasterizer.cpp']
    if obj.exists():
        paths.append(obj)
    result = dict(scope='compile only; no link, GPU, mapping, fast clear or PNG',
                  source_revision=revision, command=cmd, cwd=entry['directory'], exit=run.returncode,
                  files=[dict(path=str(x.resolve()), sha256=hashlib.sha256(x.read_bytes()).hexdigest())
                         for x in paths])
    (out/'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(dict(exit=run.returncode, output=str(out))))
    if run.returncode:
        raise SystemExit(run.returncode)

if __name__ == '__main__':
    main()
