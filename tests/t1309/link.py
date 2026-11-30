#!/usr/bin/env python3
"""Relink the preserved T590 objects with their original T257 wrappers.
No wrappers are removed, no production runtime sources are modified.
"""
import hashlib,json,subprocess,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=Path('/home/icasula/e1-t590-native-inputs/out/t285')
ap=argparse.ArgumentParser();ap.add_argument('--renderer721',action='store_true');args=ap.parse_args()
OUT=ROOT/'out/t1309';OUT=OUT/'renderer721' if args.renderer721 else OUT;OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(cmd,name):
 (OUT/(name+'-command.json')).write_text(json.dumps(cmd,indent=2))
 with (OUT/(name+'.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=120)
 print(name,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
source=ROOT/'runtime/host/t257_page_census.c'
header=ROOT/'runtime/host/t257_page_census.h'
obj=OUT/'t257_page_census.o'
cmd=['aarch64-linux-gnu-gcc','-O2','-g','-ffunction-sections','-fdata-sections','-I'+str(BASE/'runtime-source/runtime/host'),'-I'+str(ROOT/'runtime/host'),'-I'+str(BASE/'runtime-source/runtime/switch/source'),'-c',str(source),'-o',str(obj)]
run(cmd,'wrapper-compile')
nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(obj)],text=True)
for symbol in ['__wrap_read','__wrap_write','__wrap_memset']:
 assert any(line.endswith(' T '+symbol) for line in nm.splitlines()),symbol
cmd=json.loads((BASE/'runtime-command.json').read_text())
binary=OUT/'lift-host'
for i,arg in enumerate(cmd):
 if arg.startswith('TARGET='):cmd[i]='TARGET='+str(binary)
 elif arg.startswith('VC_OBJECTS='):cmd[i]=arg+' '+str(obj)
 elif arg.startswith('LDFLAGS='):cmd[i]=arg.replace(str(BASE/'host/lift-host.map'),str(OUT/'lift-host.map'))
renderer_inputs=[]
if args.renderer721:
 rows=json.loads(Path('/home/icasula/e2-t721-pc-runtime/out/t721/rebuild-results.json').read_text())
 replacements={r['original']:r['object'] for r in rows}
 for i,arg in enumerate(cmd):
  if arg.startswith('VC_OBJECTS='):
   values=arg.split('=',1)[1].split()
   values=[replacements.get(x,x) for x in values]
   cmd[i]='VC_OBJECTS='+' '.join(values)
 for r in rows:
  assert r['rc']==0
  q=Path(r['object']);renderer_inputs.append({'path':str(q),'sha256':sha(q),'source':r['source']})
 assert renderer_inputs
run(cmd,'link')
elf=subprocess.check_output(['aarch64-linux-gnu-readelf','-h',str(binary)],text=True)
assert 'AArch64' in elf
symbols=subprocess.check_output(['aarch64-linux-gnu-nm',str(binary)],text=True)
required=['__wrap_read','__wrap_write','__wrap_memset','__wrap_lift_patch_imports','lift_vc_bridge_start','lift_vc_init','vkGetInstanceProcAddr']
for name in required:assert any(line.split() and line.split()[-1]==name for line in symbols.splitlines()),name
assert not any(' T t257_begin' in line for line in symbols.splitlines()),'Census must remain inactive in preserved runtime'
(OUT/'elf-header.txt').write_text(elf)
(OUT/'symbols.txt').write_text(symbols)
report={'task':'T1309 (banco Vulkan real)','source':str(source),'source_sha256':sha(source),'header_sha256':sha(header),'wrapper_object_sha256':sha(obj),'binary':str(binary),'binary_sha256':sha(binary),'architecture':'AArch64','wrapper_symbols':required[:3],'wrapped_functions_preserved':True,'census_armed':False,'contract':'Original wrappers forward to libc while census inactive. Protected-page I/O and memset paths preserved in source, no new census enabled.','renderer':'T590 in-process ARM64 video_core, lift_videocore_bridge -> lift_vc_init','gpu_device_observed_this_run':None,'movie_opened':False,'movie_end':False,'crash_reproduced':False,'runtime_source_modified':False,'renderer721_inputs':renderer_inputs}
(OUT/'link-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
