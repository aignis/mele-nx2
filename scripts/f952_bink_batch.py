#!/usr/bin/env python3
"""Generate d01..d11, then validate using E3's exact adapter; never open d00 for writing."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent;repo=here.parent
work=Path('/home/icasula/e2-f952-d00-20261124'); root=Path('/mnt/c/Users/halco/e2-f952-bink-20261124')
header=subprocess.check_output(['git','-C',str(repo),'show','31113d79:windows-f952-d00-20261124/f952_abi_adapter.hpp']);(work/'f952_abi_adapter.hpp').write_bytes(header)
cmd=['clang++-19','-std=c++23','-stdlib=libc++','-O2','-I'+str(work),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(here/'f952_bink_schema_check.cpp'),'-o',str(work/'schema_check')]
r=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(work/'schema-build.log').write_text(r.stdout+r.stderr)
if r.returncode: raise RuntimeError('adapter compile failed: '+r.stderr[-2000:])
rows=[]
for i in range(1,12):
 name=f'd{i:02}';out=root/name
 if not out.exists():
  cmd=[sys.executable,str(here/'f952_bink_export.py'),'--dispatch',name,'--out',str(out)]
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(work/(name+'-batch.log')).write_text(r.stdout+r.stderr)
  print(name,'export rc',r.returncode,flush=True)
  if r.returncode: print((r.stdout+r.stderr)[-3500:],flush=True);raise SystemExit(r.returncode)
 m=json.loads((out/(name+'_metadata.json')).read_text()); manifest=json.loads((out/'manifest.json').read_text())
 def checkhash(path,expected):
  actual=hashlib.sha256(path.read_bytes()).hexdigest()
  if actual!=expected:raise RuntimeError(f'{path} SHA mismatch')
  return actual
 spv=out/(name+'_f952.spv');meta=out/(name+'_metadata.json')
 checkhash(spv,manifest['spirv']['sha256']);checkhash(meta,manifest['metadata']['sha256'])
 c=subprocess.run([str(work/'schema_check'),str(meta),str(spv)],capture_output=True,text=True,timeout=20)
 (work/(name+'-schema.log')).write_text(c.stdout+c.stderr)
 print(name,'adapter rc',c.returncode,c.stdout.strip(),flush=True)
 if c.returncode: print(c.stderr,flush=True);raise SystemExit(c.returncode)
 images=[dict(binding=b['binding'],type=b['spirv_declared_image_type'],format=b['format']) for b in m['bindings'] if 'spirv_declared_image_type' in b]
 slots=[b['buffer_slot'] for b in m['bindings'] if 'buffer_slot' in b]
 if len(slots)!=len(set(slots)):raise RuntimeError(name+' duplicate buffer slot')
 rows.append(dict(dispatch=name,spv_sha256=manifest['spirv']['sha256'],metadata_sha256=manifest['metadata']['sha256'],binding_count=len(m['bindings']),buffer_slots=slots,spirv_images=images,vgprs=m['runtime_info']['num_allocated_vgprs'],ud_mask=m['push_data']['ud_mask'],reflection=m['reflection'],adapter=c.stdout.strip()))
(work/'batch-summary.json').write_text(json.dumps(dict(adapter_commit='31113d79',adapter_sha256=hashlib.sha256(header).hexdigest(),dispatches=rows),indent=2)+'\n')
print('BATCH_PASS',len(rows),flush=True)
