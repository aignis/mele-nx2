"""T1320 (caja negra ligera): isolated joint archive from sealed115, no NRO."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/v/masseffect/me1-sw2/out/t1315-candidate115')
PREFIX='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
EXPECTED='2c88db841c445517ce19e43b2b7d2120e918b1aaf322d27f5fe6eb320e5f0763'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
 assert a in s,a
 return s.replace(a,b)
def patch(name,s):
 original=s
 if name=='vk_rasterizer.cpp':
  bda='std::ranges::any_of(pipeline->GetStage(Shader::LogicalStage::Compute).buffers,[](const auto& d){return d.buffer_type==Shader::BufferType::BdaPagetable;})'
  s=replace(s,'    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);',
   '''    Blackbox116::Capture(scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick(),pipeline->Handle(),pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,set_writes,push_data,false,cs_program.dim_x,cs_program.dim_y,cs_program.dim_z);
    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);''')
  s=replace(s,'    cmdbuf.dispatchIndirect(buffer->Handle(), base);',
   '''    Blackbox116::Capture(scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick(),pipeline->Handle(),pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,set_writes,push_data,true,0,0,0,buffer->Handle(),base,size);
    cmdbuf.dispatchIndirect(buffer->Handle(), base);''')
  s=s.replace('false,cs_program.dim_x,cs_program.dim_y,cs_program.dim_z);','false,cs_program.dim_x,cs_program.dim_y,cs_program.dim_z,vk::Buffer{},0,0,'+bda+');')
  s=s.replace('true,0,0,0,buffer->Handle(),base,size);','true,0,0,0,buffer->Handle(),base,size,'+bda+');')
  return replace(s,'namespace Vulkan {','#include "capture116.h"\nnamespace Vulkan {')
 if name in ('vk_scheduler.cpp','vk_master_semaphore.cpp'):
  for hook in ['submit','counter','wait']:
   import re
   s=re.sub(r'Journal115::Fatal\(\); (T514::DeviceLost\([^;]+"'+hook+r'"\);)',r'Blackbox116::Dump("DeviceLost/'+hook+r'"); Journal115::Fatal(); \1',s)
 if name=='buffer.cpp':
  s=replace(s,' ASSERT_MSG(buffer.bda_addr!=0,"Imported arena has no BDA");',' ASSERT_MSG(buffer.bda_addr!=0,"Imported arena has no BDA");\n Blackbox116::Create(1,Blackbox116::Id(buffer.buffer),size);\n Blackbox116::Address(Blackbox116::Id(buffer.buffer),buffer.bda_addr);')
  s=replace(s,'    buffer = vk::Buffer{unsafe_buffer};','    buffer = vk::Buffer{unsafe_buffer};\n    Blackbox116::Create(1,Blackbox116::Id(buffer),buffer_ci.size);')
  s=replace(s,'        vmaDestroyBuffer(allocator, buffer, allocation);','        Blackbox116::Life(3,1,Blackbox116::Id(buffer));\n        vmaDestroyBuffer(allocator, buffer, allocation);')
  s=replace(s,'        bda_addr = bda_result;','        bda_addr = bda_result;\n        Blackbox116::Address(Blackbox116::Id(buffer),bda_result);')
  s=replace(s,'    return {mapped_data.data() + offset, offset};','    Blackbox116::Life(4,1,Blackbox116::Id(Handle()),offset,size,scheduler->CurrentTick(),scheduler->GetMasterSemaphore()->KnownGpuTick());\n    return {mapped_data.data() + offset, offset};')
 if name=='buffer_cache.cpp':
  s=replace(s,'    const auto retirement = scheduler.CurrentTick();','    const auto retirement = scheduler.CurrentTick();\n    Blackbox116::Life(2,1,Blackbox116::Id(buffer.Handle()),0,bytes,retirement,scheduler.GetMasterSemaphore()->KnownGpuTick());')
  s=replace(s,'        slot_buffers.erase(buffer_id);','        Blackbox116::Life(3,1,Blackbox116::Id(slot_buffers[buffer_id].Handle()),0,bytes,scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick());\n        slot_buffers.erase(buffer_id);')
 if name=='texture_cache.cpp':
  s=replace(s,'    Image& image = slot_images[image_id];\n    ASSERT_MSG(!image.IsTracked()', '    Image& image = slot_images[image_id];\n    Blackbox116::Life(2,3,Blackbox116::Id(image.GetImage()),0,image.info.guest_size,scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick());\n    ASSERT_MSG(!image.IsTracked()')
 if name=='image_view.cpp':
  s=replace(s,'    image_view = std::move(view);','''    image_view = std::move(view);
    Blackbox116::Create(2,Blackbox116::Id(*image_view),image.info.guest_size,image.info.guest_address,Blackbox116::Id(image.GetImage()),uint64_t(info.range.base.level)|(uint64_t(info.range.base.layer)<<32),uint64_t(info.range.extent.levels)|(uint64_t(info.range.extent.layers)<<32));''')
  s=replace(s,'ImageView::~ImageView() = default;','ImageView::~ImageView() { if(image_view) Blackbox116::Life(3,2,Blackbox116::Id(*image_view)); }')
 if name=='image.cpp':
  s=replace(s,'    image = vk::Image{unsafe_image};','    image = vk::Image{unsafe_image};\n    Blackbox116::Create(3,Blackbox116::Id(image));')
  s=replace(s,'        vmaDestroyImage(allocator, image, allocation);','        Blackbox116::Life(3,3,Blackbox116::Id(image));\n        vmaDestroyImage(allocator, image, allocation);')
 if name=='backend.cpp':
  s=replace(s,'  Candidate115::Freeze(', '  char path116[1024];\n  if(lift_session_path(path116,sizeof(path116),"candidate116-blackbox.bin")) Blackbox116::Start(path116);\n  Candidate115::Freeze(')
 return '#include "blackbox116.h"\n'+s if s!=original else s
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);a=ap.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
 manifest=json.loads((BASE/'manifest.json').read_text());assert all(sha(BASE/k)==v['sha256'] for k,v in manifest.items())
 assert sha(BASE/'libshadps4_videocore_sw2.a')==EXPECTED
 shutil.copytree(BASE/'source',o/'source');src=o/'source'
 for f in ['blackbox116.h','capture116.h']:shutil.copyfile(HERE/f,src/f)
 native=json.loads((BASE/'native-receipt.json').read_text());rows=native['objects']
 plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
 for r in plan:
  if r['member'] in ['src__video_core__texture_cache__image.cpp.o','src__video_core__texture_cache__image_view.cpp.o']:
   c=r['original_command'].copy();p=Path(c[c.index('-c')+1]);shutil.copyfile(p,src/p.name);rows.append(dict(member=r['member'],command=c))
 changed=[]
 for row in rows:
  c=row['command'].copy();p=Path(c[c.index('-c')+1]);dst=src/p.name
  original=dst.read_text();updated=patch(p.name,original);dst.write_text(updated)
  if original==updated:continue
  c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(dst);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
  row.update(command=c,source_sha256=sha(dst))
  with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
  assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(o/row['member'])],text=True)
  row['object_sha256']=sha(o/row['member']);changed.append(row);print('PASS',row['member'],flush=True)
 lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(BASE/lib.name,lib)
 subprocess.run([PREFIX+'ar','rD',str(lib),*[str(o/r['member']) for r in changed]],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
 (o/'native-receipt.json').write_text(json.dumps(dict(task='T1320 (caja negra ligera)',candidate=116,base_archive_sha256=EXPECTED,archive_sha256=sha(lib),objects=changed),indent=2)+'\n')
if __name__=='__main__':main()
