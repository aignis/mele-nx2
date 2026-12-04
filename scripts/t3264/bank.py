"""Run selected OFF producers and HUD under QEMU user-mode; no Horizon/NRO boot."""
from pathlib import Path
import subprocess
W=Path(__file__).resolve().parents[2]
# Existing Clang cross driver, installed libstdc++ headers/runtime; no install.
B=Path('/tmp/me1-build/t3264');B.mkdir(parents=True,exist_ok=True)
lib=B/'lib';lib.mkdir(exist_ok=True);target=lib/'libstdc++.so'
if not target.exists():target.symlink_to('/usr/aarch64-linux-gnu/lib/libstdc++.so.6')
driver=B/'qemu-cxx'
driver.write_text('#!/bin/sh\nexec /usr/bin/clang++-19 --target=aarch64-linux-gnu -nostdinc++ -isystem /usr/include/c++/13 -isystem /usr/include/x86_64-linux-gnu/c++/13 -L/tmp/me1-build/t3264/lib "$@"\n')
driver.chmod(0o755)
s=(W/'scripts/t3263/test.py').read_text(encoding='utf-8-sig').replace('t3263','t3264').replace('refs/heads/e2/t3264-off-final-bank','refs/heads/e2/t3264-off-nro')
# Modify the generated E3 driver immediately before it is saved/executed.
point="(O/'bank-generator.py').write_text(s)"
insert="""
s=s.replace("'gcc'", "'aarch64-linux-gnu-gcc'").replace("'g++'", "'/tmp/me1-build/t3264/qemu-cxx'")
s=s.replace("[str(B/'bank'),case]", "['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case]")
"""
s=s.replace(point,insert+'\n'+point)
# Preserve link/package handoffs: bank owns separate subdirectory.
s=s.replace("O=R/'out/t3264'", "O=R/'out/t3264/bank'")
s=s.replace("O.mkdir(exist_ok=True)","O.mkdir(parents=True,exist_ok=True)")
exec(compile(s,'T3264 QEMU candidate producers','exec'),dict(__file__=str(W/'scripts/t3264/bank.py'),__name__='__main__'))


