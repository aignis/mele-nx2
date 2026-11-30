import argparse,json,shutil,subprocess,hashlib
from pathlib import Path
PREFIX='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert a in s,a;return s.replace(a,b)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out;o.mkdir(parents=True,exist_ok=False);src=o/'source';shutil.copytree(a.base/'source',src);shutil.copyfile(Path(__file__).with_name('va1354.h'),src/'va1354.h')
 receipt=json.loads((a.base/'native-receipt.json').read_text());assert sha(a.base/'libshadps4_videocore_sw2.a')==receipt['archive_sha256'];basehash=receipt['archive_sha256'];rows={r['member']:r for r in receipt['objects']}
 # Actual vk_instance compiled in115, absent from116's changed-member subset.
 prior=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1315-candidate115/native-receipt.json').read_text())
 for row in prior['objects']:
  if row['member'].endswith('vk_instance.cpp.o'):rows[row['member']]=row
 s=(src/'vk_instance.cpp').read_text();s=rep(s,'    device = std::move(dev);','    VA1354::enabled = bool(device_chain.get<vk::PhysicalDeviceVulkan12Features>().bufferDeviceAddress);\n    std::snprintf(VA1354::driver,sizeof(VA1354::driver),"%s",properties.deviceName.data());\n    device = std::move(dev);')
 s=rep(s,'    const VkResult result = vmaCreateAllocator(&allocator_info, &allocator);','    const VkResult result = vmaCreateAllocator(&allocator_info, &allocator);\n    VA1354::allocator_bda = result==VK_SUCCESS && bool(allocator_info.flags & VMA_ALLOCATOR_CREATE_BUFFER_DEVICE_ADDRESS_BIT);')
 (src/'vk_instance.cpp').write_text('#include "va1354.h"\n'+s)
 s=(src/'buffer.cpp').read_text();s=rep(s,'        vmaDestroyBuffer(allocator, buffer, allocation);','        VA1354::Retire(Blackbox116::Id(buffer));\n        vmaDestroyBuffer(allocator, buffer, allocation);')
 s=rep(s,'    if (with_bda) {','    VmaAllocationInfo va_info{};\n    vmaGetAllocationInfo(allocator,allocation,&va_info);\n    const auto va_usage=uint64_t(static_cast<VkBufferUsageFlags>(buffer_ci.usage));\n    const bool va_eligible=VA1354::Eligible(va_usage,VA1354::allocator_bda);\n    if (with_bda) {\n        ASSERT_MSG(va_eligible,"T1354 BDA prerequisites not accredited");')
 anchor='        Blackbox116::Address(Blackbox116::Id(buffer),bda_result);\n    }'
 s=rep(s,anchor,anchor+'\n    VA1354::Add(Blackbox116::Id(buffer),buffer_ci.size,bda_addr,Blackbox116::Id(vk::DeviceMemory{va_info.deviceMemory}),va_info.offset,va_info.size,va_usage,va_eligible,with_bda,"VMA");')
 s=rep(s,'    const auto device = instance->GetDevice();','    VA1354::Guest(Blackbox116::Id(Handle()),cpu_addr,cpu_addr!=0);\n    const auto device = instance->GetDevice();')
 s=rep(s,' buffer.bda_addr=inst.GetDevice().getBufferAddress',' const auto va_usage=uint64_t(T351::imported.va_usage);\n const bool va_eligible=VA1354::Eligible(va_usage,true);\n ASSERT_MSG(va_eligible,"T1354 imported BDA prerequisites not accredited");\n buffer.bda_addr=inst.GetDevice().getBufferAddress')
 s=rep(s,' Blackbox116::Address(Blackbox116::Id(buffer.buffer),buffer.bda_addr);',' Blackbox116::Address(Blackbox116::Id(buffer.buffer),buffer.bda_addr);\n VA1354::Add(Blackbox116::Id(buffer.buffer),size,buffer.bda_addr,Blackbox116::Id(vk::DeviceMemory{T351::imported.mem}),0,T351::imported.size,va_usage,va_eligible,true,"T351");\n VA1354::Guest(Blackbox116::Id(buffer.buffer),addr,true,"T351");\n VA1354::Dump("startup/T351");')
 s=rep(s,'    ReserveWatches(current_watches, WATCHES_INITIAL_RESERVE);','    VA1354::Guest(Blackbox116::Id(Handle()),0,false,"stream/staging");\n    ReserveWatches(current_watches, WATCHES_INITIAL_RESERVE);')
 (src/'buffer.cpp').write_text('#include "va1354.h"\n'+s)
 tree=Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree');s=(tree/'t351_host_import.h').read_text();s=rep(s,'bool mapped{};','bool mapped{}; VkBufferUsageFlags va_usage{};');s=rep(s,' imported={device,mem,b,req.size,limits.atom,true};',' imported={device,mem,b,req.size,limits.atom,true};\n imported.va_usage=bc.usage;');s=rep(s,'inline void Destroy() {','inline void Destroy() { VA1354::Retire((uint64_t)imported.buffer);')
 (src/'t351_host_import.h').write_text('#include "va1354.h"\n'+s)
 s=(src/'blackbox116.h').read_text();s=rep(s,'inline void Dump(const char* hook) {','inline void Dump(const char* hook) {\n VA1354::lost=true;VA1354::Dump(hook);');(src/'blackbox116.h').write_text('#include "va1354.h"\n'+s)
 s=(src/'backend.cpp').read_text();anchor='  Candidate115::Freeze(';s=rep(s,anchor,'  char path1354[1024];if(lift_session_path(path1354,sizeof(path1354),"candidate1354-va.log")) VA1354::Start(path1354);\n'+anchor);(src/'backend.cpp').write_text(s)
 changed=[]
 # All116 objects include shared blackbox inline: rebuild to avoid COMDAT mixing old fatal hooks.
 for row in rows.values():
  c=row['command'].copy();name=Path(c[c.index('-c')+1]).name;p=src/name
  assert p.exists(),p
  c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(p);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
  with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
  assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(o/row['member'])],text=True)
  row.update(command=c,source_sha256=sha(p),object_sha256=sha(o/row['member']));changed.append(row);print('PASS',row['member'],flush=True)
 lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(a.base/lib.name,lib);subprocess.run([PREFIX+'ar','rD',str(lib),*[str(o/r['member']) for r in changed]],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
 receipt.update(task='T1354 (telemetría de direcciones VA)',base116_sha256=basehash,archive_sha256=sha(lib),objects=changed);(o/'native-receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS',sha(lib))
if __name__=='__main__':main()
