#!/usr/bin/env python3
"""Executed compile/link receipts for the exact NRO 10 make invocation."""
from pathlib import Path
import json,os,subprocess,sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi
kind,compiler,*args=sys.argv[1:];cwd=str(Path.cwd());root=Path(os.environ.get('T8_ABI_ROOT',str(r/'out/candidate10-abi'))).resolve();root.mkdir(exist_ok=True);(root/'runtime').mkdir(exist_ok=True)
command=[compiler,*args]
if kind=='compile':
 if '-c' not in args:raise SystemExit(subprocess.run(command).returncode)
 source,obj=abi.source_output(command,cwd);(root/'runtime'/(Path(obj).name+'.recipe.json')).write_text(json.dumps({'command':command,'cwd':cwd},indent=2)+'\n');abi.capture(command,cwd,root/'runtime'/(Path(obj).name+'.json'))
else:
 for i,a in enumerate(command):
  if a.startswith('-Wl,-Map,'):command[i]='-Wl,-Map,'+str((Path(cwd)/a[len('-Wl,-Map,'):]).resolve())
 elf=command[command.index('-o')+1];mapfile=next(a[len('-Wl,-Map,'):] for a in command if a.startswith('-Wl,-Map,'))
 prior=json.loads((r/'docs/reports/abi-preflight-20261124/baseline09-catalog.json').read_text())
 oldbuild=str(r/'runtime/switch/build-09-ME1-videocore-2c0-profile-oom');newbuild=str(Path(cwd));oldlib=str(r/'out/candidate09-library-closure/libshadps4_videocore_sw2.a');newlib=str(Path(os.environ.get('T8_CANDIDATE_LIBRARY',str(r/'out/candidate10-library/libshadps4_videocore_sw2.a'))).resolve())
 inputs=sorted({x['path'].replace(oldbuild,newbuild).replace(oldlib,newlib) for x in prior['providers']})
 recipe={'command':command,'cwd':cwd,'elf':elf,'map':mapfile,'inputs':inputs,'configuration_files':['/opt/devkitpro/libnx/switch.specs','/opt/devkitpro/libounce/switch.ld',str(r/'runtime/switch/Makefile.runtime-lift'),str(Path(cwd)/'filelist.txt')],'nm':'/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','tls_policy':prior['tls_policy']}
 (root/'link-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
 abi.capture_link(recipe,root/'link-catalog.json')
