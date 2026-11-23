"""Verify the authorized native hosted toolchain; run under Linux/WSL."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

SOURCE = '''#include <expected>
#include <span>
#include <format>
#include <string>
#include <iostream>
int main() {
    int values[] = {20, 3};
    std::span<int> view(values);
    std::expected<int, std::string> result = view[0] + view[1];
    auto text = std::format("C++{} hosted PASS", result.value());
    std::cout << text << '\\n';
    return text == "C++23 hosted PASS" ? 0 : 1;
}
'''

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cxx', default='g++-13')
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = out/'probe.cpp'
    source.write_text(SOURCE)
    steps = []
    for label, command in [('version', [args.cxx, '--version']),
                           ('compile', [args.cxx, '-std=c++23', str(source), '-o', str(out/'probe')]),
                           ('run', [str(out/'probe')])]:
        run = subprocess.run(command, capture_output=True, text=True)
        (out/(label+'.stdout.log')).write_text(run.stdout)
        (out/(label+'.stderr.log')).write_text(run.stderr)
        steps.append(dict(label=label, command=command, exit=run.returncode))
        if run.returncode:
            break
    paths = [x for x in out.iterdir() if x.is_file()] + [Path(__file__).resolve()]
    (out/'result.json').write_text(json.dumps(dict(steps=steps, files=[
        dict(path=str(x), sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in paths]), indent=2))
    print(json.dumps(steps))
    raise SystemExit(steps[-1]['exit'])

if __name__ == '__main__':
    main()
