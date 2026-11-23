"""Windows clang -> Linux ELF: distinguish frontend, runtime and hosted headers.

No package installation, toolchain wrapper, GPU calls or system configuration.
Run from Windows with WSL available. Keep the output under a /mnt/<drive> path.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--clang', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    linux = '/mnt/' + out.drive[0].lower() + out.as_posix()[2:]
    commands = []

    def run(label, command):
        result = subprocess.run(command, capture_output=True, text=True)
        (out/(label+'.stdout.log')).write_text(result.stdout, encoding='utf-8')
        (out/(label+'.stderr.log')).write_text(result.stderr, encoding='utf-8')
        commands.append(dict(label=label, command=command, exit=result.returncode))
        return result.returncode

    sources = {
        'language': 'constexpr int mode(){ if consteval {return 23;} else {return 0;} }\n'
                    'static_assert(mode()==23); extern "C" int main(){return mode();}\n',
        'vector': '#include <vector>\nstd::vector<int> values{1,2,3};\n',
        'span': '#include <span>\nint sum(std::span<int> v){return v.front();}\n',
        'expected': '#include <expected>\nstd::expected<int,int> value=23;\n',
        'runtime': 'extern "C" int main(){int* p=new int(42); int v=*p; delete p; return v==42?0:1;}\n',
    }
    run('clang-version', [str(a.clang), '--version'])
    for label, source in sources.items():
        path = out/(label+'.cpp')
        path.write_text(source, encoding='utf-8')
        run(label, [str(a.clang), '--target=x86_64-linux-gnu', '-std=c++23',
                    '-fPIE', '-O0', '-v', '-c', str(path), '-o', str(out/(label+'.o'))])
    (out/'start.s').write_text('.global _start\n.text\n_start:\n and $-16,%rsp\n'
                              ' call main\n mov %eax,%edi\n call exit@PLT\n'
                              '.section .note.GNU-stack,"",@progbits\n')
    run('as-version', ['wsl', '--', 'as', '--version'])
    run('ld-version', ['wsl', '--', 'ld', '--version'])
    assembled = run('assemble', ['wsl', '--', 'as', '--64', '-o', linux+'/start.o', linux+'/start.s'])
    if not assembled and (out/'runtime.o').exists():
        linked = run('link-runtime', ['wsl', '--', 'ld', '-pie', '--dynamic-linker',
            '/lib64/ld-linux-x86-64.so.2', '-o', linux+'/runtime-probe',
            linux+'/start.o', linux+'/runtime.o',
            '/usr/lib/x86_64-linux-gnu/libstdc++.so.6',
            '/usr/lib/x86_64-linux-gnu/libgcc_s.so.1',
            '/usr/lib/x86_64-linux-gnu/libc.so.6'])
        if not linked:
            run('run-runtime', ['wsl', '--', linux+'/runtime-probe'])
            run('elf-runtime', ['wsl', '--', 'readelf', '-h', '-d', linux+'/runtime-probe'])
    files = [x for x in out.iterdir() if x.is_file()] + [Path(__file__).resolve(), a.clang]
    result = dict(scope='synthetic toolchain checks only; no f952 or Vulkan execution',
                  commands=commands, files=[dict(path=str(x), sha256=hashlib.sha256(x.read_bytes()).hexdigest())
                                             for x in files])
    (out/'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps([{k:r[k] for k in ('label','exit')} for r in commands]))

if __name__ == '__main__':
    main()
