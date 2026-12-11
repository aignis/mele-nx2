"""WSL preflight for E1 coherent port; no links or network. Requires new compile receipt."""
import argparse,hashlib,json,subprocess,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--object',required=True);p.add_argument('--receipt',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2519-ticket22';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];F='506238816c9fae32768354fa0b1a5591f562cff0'
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p])
def sha(b):return hashlib.sha256(b).hexdigest()
obj=Path(a.object);rec=json.loads(Path(a.receipt).read_text());digest=sha(obj.read_bytes())
assert digest!='887137f04b2cb2ac6d76ce17dc843cbb1c70af781e98dcec209dc7675e23cdf0'
assert digest==rec['object']['sha256']
rows=[]
for x in rec['sources']+rec['headers']:
 if x.get('origin')!='git':continue
 assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']==sha(blob(x['commit'],x['git_path']))
 path=x['git_path']
 if path.startswith('renderer/'):
  assert sha(blob(a.commit,path))==x['git_blob_sha256'],path
  if path.endswith(('.h','.hpp')) and not path.endswith('/t2217_trace.h'):
   assert blob(F,path)==blob(a.commit,path),('F4 header mismatch',path)
 rows.append({'path':path,'sha256':x['git_blob_sha256']})
backend='renderer/base133/layers/01/backend.cpp'
assert any(x['git_path']==backend for x in rec['sources'])
changed=subprocess.check_output(G+['diff','--name-only',F,a.commit,'--','renderer/'],text=True).splitlines()
# Uncompiled integration implementations are excluded by archive-member identity; check only compiled closure above.
assert b'T2217' not in blob(a.commit,backend)
base=blob('6410f4da',backend)
actual=blob(a.commit,backend)
assert actual==base.replace(b'  },bytes);\n  return 0;',b'  },bytes);\n  c->work->Run([c]{c->wait_pending();});\n  return 0;'), 'unexpected source delta vs coherent port'
assert 'renderer/base133/layers/01/backend.cpp' in changed
asm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr','--disassemble=lift_vc_init',str(obj)],text=True)
anchor=asm.index('R_AARCH64_CALL26\t_ZN6Vulkan10RasterizerC1');before=asm[:anchor];alloc=before.rindex('R_AARCH64_CALL26\t_Znwm');chunk=before[max(0,alloc-700):alloc]
low=int(re.findall(r'mov\s+x0, #0x([0-9a-f]+)',chunk)[-1],16);high=int(re.findall(r'movk\s+x0, #0x([0-9a-f]+), lsl #16',chunk)[-1],16)
assert low+(high<<16)==173968
(O/'backend-init.asm').write_text(asm)
result=dict(task='T2519',status='PREFLIGHT_PASS',f4_commit=F,port_commit=a.commit,object=str(obj),object_sha256=digest,compile_receipt=str(Path(a.receipt)),compile_receipt_sha256=sha(Path(a.receipt).read_bytes()),Rasterizer_allocation=173968,verified=rows,diagnostic_slot=2,diagnostic_limit=2,forced_wait=True,overlay_changed=False,production_trace=False,remaining_renderer_members='Must be proved byte-identical to F4 during archive replacement')
(O/'preflight.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS coherent F4 headers, receipt blobs and actual Rasterizer allocation 173968')
