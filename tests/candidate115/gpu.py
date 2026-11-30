"""Real captured shader + exact existing Switch scheduler on lavapipe.
Tests A's real deferred callback against source bytes read by the shader, B's
actual memory dependency, direct/indirect dispatch, and OFF exclusion.
Arena rotation remains covered separately by extracted-method ASan tests.
"""
import argparse
import json
from pathlib import Path
import subprocess

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--only');a=ap.parse_args()
    root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
    o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
    original=(root/'tests/t1172_capture/lavapipe.cpp').read_text()
    results=[]
    for name,on,indirect in [('off-direct',False,False),('ab-direct',True,False),('ab-indirect',True,True),('ab-image',True,False)]:
        if a.only and name!=a.only:continue
        s=original.replace('#include "t351_host_import.h"',f'#include "t351_host_import.h"\n#include "{here}/barrier115.h"')
        s=s.replace('VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|','VK_BUFFER_USAGE_INDIRECT_BUFFER_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|')
        start='  Event("inputs_verified",snap.ordinal,snap.tick);accepted=true;'
        if on:
            s=s.replace(start,start+'''
  Candidate115::a=true;Candidate115::b=true;bool released115=false;
  auto keep115=std::make_unique<Candidate115::Preparation>(scheduler);
  Candidate115::Retire(scheduler,[&]{
      memset((uint8_t*)T351::capture_map+4096,0,ranges[1]);released115=true;
  });
  scheduler.Finish();assert(!released115);
''')
        if name=='ab-image':
            marker='  scheduler.Finish();assert(!released115);'
            s=s.replace(marker,r'''
+  VkImage image115{};VkDeviceMemory memory115{};bool image_released115=false;
+  VkImageCreateInfo ici115{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ici115.imageType=VK_IMAGE_TYPE_2D;
+  ici115.format=VK_FORMAT_R8G8B8A8_UNORM;ici115.extent={1,1,1};ici115.mipLevels=1;ici115.arrayLayers=1;
+  ici115.samples=VK_SAMPLE_COUNT_1_BIT;ici115.tiling=VK_IMAGE_TILING_OPTIMAL;
+  ici115.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;ici115.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
+  OK(v.vkCreateImage(dev,&ici115,nullptr,&image115));VkMemoryRequirements req115{};v.vkGetImageMemoryRequirements(dev,image115,&req115);
+  uint32_t type115=0;while(!(req115.memoryTypeBits&(1u<<type115)))++type115;
+  VkMemoryAllocateInfo ai115{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,nullptr,req115.size,type115};
+  OK(v.vkAllocateMemory(dev,&ai115,nullptr,&memory115));OK(v.vkBindImageMemory(dev,image115,memory115,0));
+  Candidate115::Retire(scheduler,[&]{v.vkDestroyImage(dev,image115,nullptr);v.vkFreeMemory(dev,memory115,nullptr);image_released115=true;});
+  scheduler.Finish();assert(!released115&&!image_released115);
+'''.replace('\n+','\n'))
            image_commands=r'''
+  VkImageMemoryBarrier ib115{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};ib115.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED;
+  ib115.newLayout=VK_IMAGE_LAYOUT_GENERAL;ib115.srcQueueFamilyIndex=ib115.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;
+  ib115.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;ib115.image=image115;ib115.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
+  v.vkCmdPipelineBarrier(VkCommandBuffer(cb),VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,1,&ib115);
+  VkClearColorValue color115{};color115.float32[0]=color115.float32[3]=1.0f;
+  v.vkCmdClearColorImage(VkCommandBuffer(cb),image115,VK_IMAGE_LAYOUT_GENERAL,&color115,1,&ib115.subresourceRange);
+  ib115.oldLayout=VK_IMAGE_LAYOUT_GENERAL;ib115.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;ib115.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
+  v.vkCmdPipelineBarrier(VkCommandBuffer(cb),VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,1,&ib115);
+  VkBufferImageCopy copy115{};copy115.bufferOffset=24576;copy115.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy115.imageExtent={1,1,1};
+  v.vkCmdCopyImageToBuffer(VkCommandBuffer(cb),image115,VK_IMAGE_LAYOUT_GENERAL,T351::imported.buffer,1,&copy115);
+  vk::MemoryBarrier2 visible115{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,
+    .dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead};
+  cb.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&visible115});
+'''.replace('\n+','\n')
            s=s.replace('  v.vkCmdPushConstants(VkCommandBuffer(cb),',image_commands+'  v.vkCmdPushConstants(VkCommandBuffer(cb),')
            s=s.replace('keep115.reset();scheduler.Finish();assert(released115);','''
+  assert(!image_released115);assert(T351::Sync(24576,4,false));
+  const uint8_t expected115[4]={255,0,0,255};assert(!memcmp((uint8_t*)T351::capture_map+24576,expected115,4));
+  keep115.reset();scheduler.Finish();assert(released115&&image_released115);'''.replace('\n+','\n'))
        dispatch='v.vkCmdDispatch(VkCommandBuffer(cb),snap.groups[0],snap.groups[1],snap.groups[2]);'
        replacement=dispatch
        if indirect:
            s=s.replace(start,start+'''
  memcpy((uint8_t*)T351::capture_map+16384,snap.groups,12);
  assert(T351::Sync(16384,12,true));
''')
            replacement='''vk::MemoryBarrier2 indirect115{.srcStageMask=vk::PipelineStageFlagBits2::eHost,
 .srcAccessMask=vk::AccessFlagBits2::eHostWrite,.dstStageMask=vk::PipelineStageFlagBits2::eDrawIndirect,
 .dstAccessMask=vk::AccessFlagBits2::eIndirectCommandRead};
 cb.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&indirect115});
 v.vkCmdDispatchIndirect(VkCommandBuffer(cb),T351::imported.buffer,16384);++dispatches;
 commands<<"vkCmdDispatchIndirect offset=16384\\n";'''
        replacement+='Candidate115::AfterDispatch(cb);'
        if on:replacement+='keep115->Consumed(scheduler.CurrentTick());assert(!released115);'
        s=s.replace(dispatch,replacement)
        s=s.replace('  Save("expected.bin",expected.data(),expected.size());',
                    '  Save("expected.bin",expected.data(),expected.size());'+('''
  assert(!released115);keep115.reset();scheduler.Finish();assert(released115);
  assert(Candidate115::barriers==1);''' if on else 'assert(Candidate115::barriers==0);'))
        if on:s=s.replace('submits==3','submits==5')
        runner=o/(name+'.cpp');runner.write_text(s)
        command=['python3',str(root/'tests/t1172_capture/lavapipe.py'),str(o/name),str(a.capture),'--runner',str(runner)]
        with (o/(name+'.log')).open('w') as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
        # Each mode checks witness + original full 512-byte destination and both inputs.
        logs=list((o/name).rglob('*commands*'))
        texts='\n'.join(p.read_text(errors='replace') for p in logs if p.is_file())
        # Verify the actual Vulkan memory barrier masks, not just source presence.
        expected='memory 2048 96 65536 98304'
        assert (expected in texts)==on,(name,logs)
        results.append(dict(mode=name,status='PASS',A=on,B=on,indirect=indirect))
        print('PASS real Vulkan',name,flush=True)
    (o/'receipt.json').write_text(json.dumps(dict(results=results,limits=[
        'host Instance adapter and exact existing scheduler; no Horizon or FPS claim',
        'source lifetime is tested with a real post-fence destructive callback; arena allocation adapter tested separately',
        'snapshot eligibility and exclusion policy unchanged from corrected111']),indent=2)+'\n')

if __name__=='__main__':main()
