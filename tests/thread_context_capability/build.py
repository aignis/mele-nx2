#!/usr/bin/env python3
# Reusable: python3 tests/thread_context_capability/build.py --out /absolute/output
import argparse, hashlib, json, os, pathlib, subprocess
a=argparse.ArgumentParser()
a.add_argument('--out',required=True)
args=a.parse_args()
src=pathlib.Path(__file__).resolve().parent
out=pathlib.Path(args.out).resolve()
out.mkdir(parents=True,exist_ok=True)
dkp=pathlib.Path(os.environ.get('DEVKITPRO','/opt/devkitpro'))
cc=dkp/'devkitA64/bin/aarch64-none-elf-gcc'
commands=[
 ['cc','-std=c11','-O2','-Wall','-Wextra','-Werror',str(src/'capability.c'),str(src/'test_protocol.c'),'-o',str(out/'test_protocol')],
 [str(out/'test_protocol')],
 [str(cc),'-std=c11','-O2','-Wall','-Wextra','-Werror','-march=armv8-a+crc+crypto','-mtune=cortex-a57','-mtp=soft','-ffunction-sections','-fdata-sections','-D__SWITCH__','-I'+str(dkp/'libnx/include'),'-c',str(src/'capability.c'),'-o',str(out/'capability.o')],
]
for cmd in commands: subprocess.run(cmd,check=True)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
receipt={'mock_protocol':'PASS (7 cases)','switch_object':'COMPILED_ONLY',
 'real_horizon_capability':'NOT_TESTED','commands':commands,
 'compiler':subprocess.check_output([str(cc),'--version'],text=True).splitlines()[0],
 'sources':{str(f):sha(f) for f in sorted(src.iterdir()) if f.is_file()},
 'object':{'path':str(out/'capability.o'),'sha256':sha(out/'capability.o')}}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+chr(10))
print(json.dumps(receipt['object']))
