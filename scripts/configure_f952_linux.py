"""Reproduce the native Linux configure gate without installing system packages.

Run under Linux/WSL. Source must be an independent f952 checkout. All outputs
are written to a fresh --out directory, never the supplied source/build of E2.
This is configuration evidence, not an image bank execution.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

REVISION = 'f952ac205b8b31f52e47c37a15e0b22b9558f2aa'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--cmake', type=Path, required=True)
    parser.add_argument('--ninja', type=Path, required=True)
    parser.add_argument('--tool-library-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, help='Explicit private build to reconfigure; logs remain in fresh --out')
    parser.add_argument('--cmake-arg', action='append', default=[])
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(
        ['git', '-C', str(args.source), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != REVISION:
        raise RuntimeError('not f952')
    env = os.environ.copy()
    # Process-local loader path for tools already extracted by earlier work.
    # No ldconfig, profile edits, package installation or host configuration.
    env['LD_LIBRARY_PATH'] = str(args.tool_library_dir.resolve()) + (
        ':' + env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    tools = {name: shutil.which(name) for name in
             ['cc', 'gcc', 'clang', 'c++', 'g++', 'clang++',
              'aarch64-linux-gnu-gcc', 'aarch64-linux-gnu-g++']}
    command = [str(args.cmake.resolve()), '-S', str(args.source.resolve()),
               '-B', str(args.build.resolve() if args.build else output/'build'), '-G', 'Ninja',
               '-DCMAKE_MAKE_PROGRAM=' + str(args.ninja.resolve()),
               '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON', *args.cmake_arg]
    result = subprocess.run(command, env=env, capture_output=True, text=True)
    (output/'configure.stdout.log').write_text(result.stdout)
    (output/'configure.stderr.log').write_text(result.stderr)
    inputs = [Path(__file__).resolve(), args.source/'CMakeLists.txt', args.cmake, args.ninja]
    evidence = dict(source_revision=revision, command=command,
                    compiler_environment={name: env.get(name) for name in ['CC', 'CXX', 'ASM']},
                    loader_path=env['LD_LIBRARY_PATH'], tools_on_path=tools,
                    exit=result.returncode, scope='configure only; no compilation or GPU execution',
                    files=[dict(path=str(p.resolve()), size=p.stat().st_size,
                                sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in inputs])
    (output/'result.json').write_text(json.dumps(evidence, indent=2))
    print(json.dumps(dict(exit=result.returncode, output=str(output))))
    raise SystemExit(result.returncode)

if __name__ == '__main__':
    main()
