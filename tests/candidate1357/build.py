import argparse,json,shutil,subprocess,hashlib
from pathlib import Path
PREFIX='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert a in s,a;return s.replace(a,b)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out;o.mkdir(parents=True,exist_ok=False);src=o/'source';shutil.copytree(a.base/'source',src);shutil.copyfile(Path(__file__).with_name('sparse1357.h'),src/'sparse1357.h');r=json.loads((a.base/'native-receipt.json').read_text());assert sha(a.base/'libshadps4_videocore_sw2.a')==r['archive_sha256'];basehash=r['archive_sha256']
 s=(src/'va1354.h').read_text();s='#include "sparse1357.h"\n'+s
 anchor='inline void Guest('
 guard=r'''
inline void GuardLog(const char* phase){
 char line[1200];int n=snprintf(line,sizeof line,"T1357 phase=%s frozen=%u requested=%u cfg_valid=%u supported=%u enabled=%u rc=%d created=%u buffer=0x%llx size=0x%llx queried_va=0x%llx va_valid=%u reserved_candidate=[0x%llx,0x%llx) sparse_space=0x%llx max_buffer=0x%llx backing=NONE bind=NONE covers_window=%u import_seen=%u import_ge4g=%u guard_accredited=%u\n",phase,Guard1357::frozen,Guard1357::requested,Guard1357::cfg_valid,Guard1357::supported,Guard1357::feature_enabled,Guard1357::rc,Guard1357::created,(unsigned long long)Guard1357::handle,(unsigned long long)Guard1357::bytes,(unsigned long long)Guard1357::va,Guard1357::va_valid,(unsigned long long)Guard1357::va,(unsigned long long)(Guard1357::va_valid?Guard1357::va+Guard1357::bytes:0),(unsigned long long)Guard1357::sparse_space,(unsigned long long)Guard1357::max_buffer,Guard1357::CoversWindow(Guard1357::va),Guard1357::import_seen,Guard1357::import_above,Guard1357::coverage);if(n>0)Write(line,size_t(n)<sizeof line?size_t(n):sizeof line-1);if(fd>=0)::fsync(fd);
}
inline void FreezeGuard(const char* path){std::call_once(Guard1357::freeze_once,[&]{auto* f=fopen(path,"r");Guard1357::requested=Guard1357::Parse(f,Guard1357::cfg_valid);if(f)fclose(f);Guard1357::frozen=true;GuardLog("cfg_frozen");});}
'''
 s=rep(s,anchor,guard+'\n'+anchor)
 s=rep(s,'if(kind)r.kind=kind;Emit(r,"mapping");return;','if(kind)r.kind=kind;Emit(r,"mapping");if(std::strcmp(r.kind,"T351")==0){Guard1357::Import(r.va);GuardLog("after_T351");}return;')
 (src/'va1354.h').write_text(s)
 s=(src/'backend.cpp').read_text();s=rep(s,'  Candidate115::Freeze(','  VA1354::FreezeGuard("sdmc:/switch/me1-sparse-guard.cfg");\n  Candidate115::Freeze(');(src/'backend.cpp').write_text(s)
 s=(src/'vk_instance.cpp').read_text()
 anchor='    if (T514::fault_enabled) {'
 s=rep(s,anchor,'''    Guard1357::supported=bool(features.sparseBinding);
    Guard1357::sparse_space=properties.limits.sparseAddressSpaceSize;
    Guard1357::max_buffer=vk13_props.maxBufferSize;
    Guard1357::feature_enabled=Guard1357::requested && Guard1357::cfg_valid && Guard1357::supported;
    device_chain.get<vk::PhysicalDeviceFeatures2>().features.sparseBinding=Guard1357::feature_enabled;
    VA1354::GuardLog("device_requirements");
'''+anchor)
 s=rep(s,'    if (device_result != vk::Result::eSuccess) {','    if (device_result != vk::Result::eSuccess) {\n        Guard1357::rc=int(device_result);VA1354::GuardLog("createDevice_failed_UNACCREDITED");')
 anchor='    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);' 
 # Switch branch only; other platform source exists but not built.
 create=r'''
    if(Guard1357::requested){
      if(!Guard1357::frozen || !Guard1357::cfg_valid || !Guard1357::feature_enabled || !VA1354::enabled || Guard1357::bytes>Guard1357::sparse_space || Guard1357::bytes>Guard1357::max_buffer || Guard1357::handle){
        VA1354::GuardLog("requirements_failed_UNACCREDITED");
      }else{
        const vk::BufferCreateInfo guard_ci{.flags=vk::BufferCreateFlagBits::eSparseBinding,.size=Guard1357::bytes,.usage=vk::BufferUsageFlagBits::eShaderDeviceAddress,.sharingMode=vk::SharingMode::eExclusive};
        auto [guard_rc,guard_buffer]=device->createBuffer(guard_ci);
        Guard1357::rc=int(guard_rc);Guard1357::created=guard_rc==vk::Result::eSuccess;
        if(Guard1357::created){
          Guard1357::handle=uint64_t(static_cast<VkBuffer>(guard_buffer));Guard1357::device=uint64_t(static_cast<VkDevice>(*device));
          if(!VA1354::lost){Guard1357::va=device->getBufferAddress(vk::BufferDeviceAddressInfo{.buffer=guard_buffer});Guard1357::va_valid=Guard1357::va && Guard1357::va<=UINT64_MAX-Guard1357::bytes;}
          VA1354::Add(Guard1357::handle,Guard1357::bytes,Guard1357::va,0,0,0,uint64_t(VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT),true,!VA1354::lost,"sparse_guard/no_backing");
        }
        VA1354::GuardLog("created_NOT_YET_ACCREDITED");
      }
    }else{VA1354::GuardLog("OFF_UNACCREDITED");}
'''
 # Replace last platform occurrence, immediately after dispatcher initialized.
 pos=s.rfind(anchor);assert pos>=0;s=s[:pos]+s[pos:].replace(anchor,anchor+'\n'+create,1)
 anchor='    vmaDestroyAllocator(allocator);'
 s=rep(s,anchor,anchor+'''\n    if(Guard1357::handle && Guard1357::device==uint64_t(static_cast<VkDevice>(*device))){device->destroyBuffer(vk::Buffer{(VkBuffer)Guard1357::handle});Guard1357::handle=0;}''')
 (src/'vk_instance.cpp').write_text(s)
 changed=[]
 for row in r['objects']:
  c=row['command'].copy();name=Path(c[c.index('-c')+1]).name
  if name not in ['backend.cpp','vk_instance.cpp','buffer.cpp']:continue
  c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(src/name);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
  with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
  assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(o/row['member'])],text=True)
  row.update(command=c,source_sha256=sha(src/name),object_sha256=sha(o/row['member']));changed.append(row);print('PASS',row['member'],flush=True)
 lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(a.base/lib.name,lib);subprocess.run([PREFIX+'ar','rD',str(lib),*[str(o/x['member']) for x in changed]],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
 r.update(task='T1357 (guardia sparse configurable)',base1354_sha256=basehash,archive_sha256=sha(lib),objects=changed);(o/'native-receipt.json').write_text(json.dumps(r,indent=2));print('PASS',sha(lib))
if __name__=='__main__':main()
