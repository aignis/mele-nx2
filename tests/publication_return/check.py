#!/usr/bin/env python3
"""Repeat host and AArch64 Linux/QEMU queue tests; optional unpacked cross C++.
Ubuntu: apt-get download g++-13-aarch64-linux-gnu libstdc++-13-dev-arm64-cross;
extract each with dpkg-deb -x <package> <tools-root>, no installation required.
The QEMU test exercises CPU queue/synchronization only, not Horizon or Vulkan.
"""
import argparse
import json
from pathlib import Path
import subprocess

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--cross-root',type=Path)
    args=ap.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    src=Path(__file__).with_name('queue_test.cpp').resolve()
    commands=[['g++','-std=c++20','-O2','-pthread',str(src),'-o',str(out/'queue-host')],[str(out/'queue-host')]]
    if args.cross_root:
        p=args.cross_root.resolve()/'usr'
        commands += [['aarch64-linux-gnu-gcc','-x','c++','-B'+str(p/'libexec/gcc-cross/aarch64-linux-gnu/13/'),
            '-std=c++20','-O2','-pthread','-static',
            *sum((['-isystem',str(p/'aarch64-linux-gnu/include/c++/13'/suffix)] for suffix in ['', 'aarch64-linux-gnu','backward']),[]),
            str(src),'-x','none',str(p/'lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a'),'-lm','-o',str(out/'queue-aarch64')],
            ['qemu-aarch64-static','-cpu','max',str(out/'queue-aarch64')]]
    for i,c in enumerate(commands):
        with (out/f'check-{i}.log').open('w') as f: subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=60)
    (out/'checks.json').write_text(json.dumps(dict(commands=commands,result='PASS',scope='CPU queue; no GPU/Horizon equivalence'),indent=2)+'\n')
    print('PASS',len(commands),'host/QEMU commands')
if __name__=='__main__': main()
