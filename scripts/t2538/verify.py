"""Verify exact F4 headers/layout and package only the two targeted objects."""
from pathlib import Path
import subprocess,json,hashlib,re
ROOT=Path('/mnt/v/masseffect/me1-sw2');O=ROOT/'out/t2538';G=['git','--git-dir='+str(ROOT/'.git')]
T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda c,p:subprocess.check_output(G+['show',c+':'+p])
objects=json.loads((O/'objects.json').read_text());commit=objects['source_commit'];headers=set()
for row in objects['objects']:
 obj=O/row['member'];assert sha(obj.read_bytes())==row['sha256']
 rec=json.loads(Path(row['receipt']).read_text());assert rec['compile_returncode']==0
 for h in rec['sources']+rec['headers']:
  assert h['sha256_before']==h['sha256_after']==h['git_blob_sha256']
 for h in rec['headers']:
  p=h['git_path']
  if p.startswith('renderer/') and not p.endswith('t2538_indirect_owner.h'):
   assert sha(blob('50623881',p))==h['git_blob_sha256'],p
   headers.add(p)
 syms=subprocess.check_output([T+'nm','-C',str(obj)],text=True)
 assert 'T2217' not in syms
 assert 'T2538::registry' in syms
 assert sha(blob(commit,'renderer/base133/base/video_core/amdgpu/liverpool.h'))==sha(blob('50623881','renderer/base133/base/video_core/amdgpu/liverpool.h'))
asm=subprocess.check_output([T+'objdump','-dr','--disassemble=lift_vc_init',str(O/'backend.cpp.o')],text=True)
before=asm[:asm.index('R_AARCH64_CALL26\t_ZN6Vulkan10RasterizerC1')];i=before.rindex('R_AARCH64_CALL26\t_Znwm');chunk=before[max(0,i-700):i]
alloc=int(re.findall(r'mov\s+x0, #0x([0-9a-f]+)',chunk)[-1],16)+(int(re.findall(r'movk\s+x0, #0x([0-9a-f]+), lsl #16',chunk)[-1],16)<<16)
assert alloc==173968
base=ROOT/'out/t2181-f2/libvideocore-f2.a';assert sha(base.read_bytes())=='c39c5846ddac01e902a4a15c75c0e75d1e44a327c702003aa2bdfd1dbb838579'
archive=O/'libvideocore-t2538.a';archive.write_bytes(base.read_bytes())
subprocess.run([T+'ar','r',str(archive),*(str(O/r['member']) for r in objects['objects'])],check=True)
members=subprocess.check_output([T+'ar','t',str(base)],text=True).splitlines();assert len(members)==187
assert subprocess.check_output([T+'ar','t',str(archive)],text=True).splitlines()==members
replaced={r['member']:r['sha256'] for r in objects['objects']};inventory=[]
for m in members:
 old=sha(subprocess.check_output([T+'ar','p',str(base),m]));new=sha(subprocess.check_output([T+'ar','p',str(archive),m]));assert new==replaced.get(m,old)
 inventory.append(dict(member=m,old_sha256=old,new_sha256=new,replaced=m in replaced))
(O/'archive-members.json').write_text(json.dumps(inventory,indent=2))
qemu=json.loads((O/'bank/qemu.json').read_text());assert qemu['status']=='PASS_QEMU_ARM64_CONTROLLED_CP';assert qemu['source_commit']==commit;assert qemu['bank_sha256']==sha((O/'bank/bank.cpp').read_bytes())
result=dict(task='T2538',status='PASS_TARGETED_COMMAND_LIFETIME_CANDIDATE',source_commit=commit,headers_equal_f4=sorted(headers),Rasterizer_allocation=alloc,archive_sha256=sha(archive.read_bytes()),members=187,replaced=len(replaced),preserved_by_hash=185,bank=json.loads((O/'bank/result.json').read_text()),qemu=qemu,limits=['No NRO link/check_nro/ISA/physical run; final gates and R0 required before upload','Inherited 185 objects retained by hash, source-to-object provenance not re-accredited','Indirect CPU snapshots enabled only on allowlisted producer-free command history; otherwise live indirect with selective wait','No arbitrary guest/resource-data snapshots; shaders, descriptors, draw arguments, texture/buffer data and synchronization words retain existing semantics','No measured CPU/memory gain or performance acceptance'])
(O/'verification.json').write_text(json.dumps(result,indent=2))
print('PASS',len(headers),'exact F4 headers; Rasterizer',alloc,'archive',result['archive_sha256'],'185 preserved')
