"""Build only: never execute the resulting mapping/image diagnostic."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--target', default='e3_f952_linux_mapping')
    p.add_argument('--parallel', type=int, default=4)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', '-C', str(a.source), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != 'f952ac205b8b31f52e47c37a15e0b22b9558f2aa':
        raise RuntimeError('wrong upstream revision')
    command = ['cmake', '--build', str(a.build.resolve()), '--target', a.target,
               '--parallel', str(a.parallel)]
    with (out/'build.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    files = [Path(__file__).resolve(), a.build/'CMakeCache.txt',
             a.build/'compile_commands.json', out/'build.log']
    executable = a.build/a.target
    if executable.is_file():
        files.append(executable)
    (out/'result.json').write_text(json.dumps(dict(source_revision=revision,
        command=command, exit=result.returncode, executed=False,
        files=[dict(path=str(x.resolve()), sha256=hashlib.sha256(x.read_bytes()).hexdigest())
               for x in files]), indent=2))
    print(json.dumps(dict(exit=result.returncode, target=a.target, executed=False)))
    raise SystemExit(result.returncode)

if __name__ == '__main__':
    main()
