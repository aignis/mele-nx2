#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Supply a Switch C++ compiler argv JSON from the integration build; no NRO link.
import json, pathlib, subprocess, sys
root=pathlib.Path(__file__).resolve().parents[3]
out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
cmd=json.loads(pathlib.Path(sys.argv[1]).read_text())
cmd=cmd[:cmd.index('-c')]
inc=root/'renderer/switch_videocore/include'
cmd[1:1]=['-I'+str(inc),'-I'+str(root/'renderer/switch_videocore/diagnostics'),'-I'+str(root/'runtime/switch/source')]
if '-include' in cmd: cmd[cmd.index('-include')+1]=str(inc/'t8_guest_memory.h')
cmd+=['-c',str(root/'renderer/switch_videocore/abi/backend.cpp'),'-o',str(out/'backend.o')]
(out/'command.json').write_text(json.dumps(cmd,indent=2))
with (out/'compile.log').open('w') as log: subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
ar=str(pathlib.Path(cmd[0]).with_name('aarch64-none-elf-ar'))
subprocess.run([ar,'rcs',str(out/'libt377_hud.a'),str(out/'backend.o')],check=True)
