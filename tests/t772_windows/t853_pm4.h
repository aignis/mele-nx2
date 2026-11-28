#pragma once
#include "video_core/amdgpu/pm4_cmds.h"
#include "core/libraries/kernel/process.h"
struct T853Access {u64 packet,address,size;bool write;u32 opcode;};
static std::vector<T853Access> t853_accesses(const Me1::Capture& cap) {
 using namespace AmdGpu;
 std::vector<T853Access> out; u64 base=0;u32 index_bytes=2;
 for(auto sub:cap.submits) {
  check(!sub.ccb_bytes,"T853 cannot prove cross-engine CCB ordering");
  auto words=cap.dwords(sub.dcb,sub.dcb_bytes);
  for(size_t i=0;i<words.size();) {
   const auto* h=reinterpret_cast<const PM4Header*>(words.data()+i);u64 packet=sub.dcb+i*4;
   check(h->type==3,"T853 unsupported PM4 type");
   size_t n=h->type3.NumWords()+1;check(n && n<=words.size()-i,"T853 packet length");
   auto opcode=h->type3.opcode.Value();
   auto event=[&](u64 a,u64 bytes,bool write) {if(write)check(h->type3.predicate==PM4Predicate::PredDisable,"T853 conditional output needs execution proof");check(bytes<=UINT64_MAX-a,"T853 address overflow");out.push_back({packet,a,bytes,write,u32(opcode)});};
   auto need=[&](size_t bytes){check(n*4>=bytes,"T853 truncated packet");};
   switch(opcode) {
   case PM4ItOpcode::EventWrite: {
    check(n*4>=8,"T853 EventWrite length");auto* p=reinterpret_cast<const PM4CmdEventWrite*>(h);
    if(p->event_index==EventIndex::ZpassDone && p->event_type==EventType::PixelPipeStatDump) {
     need(sizeof(PM4CmdEventWrite));auto a=reinterpret_cast<u64>(p->Address<u64*>());
     const int pairs=Libraries::Kernel::sceKernelIsNeoMode()?16:8;
     for(int j=0;j<pairs;++j)event(a+j*2*sizeof(u64),sizeof(u64),true);
    }break;
   }
   case PM4ItOpcode::EventWriteEop: {
    need(sizeof(PM4CmdEventWriteEop));auto* p=reinterpret_cast<const PM4CmdEventWriteEop*>(h);
    p->SignalFence([&](void* a,u64,u32 bytes){event(reinterpret_cast<u64>(a),bytes,true);},[]{});break;
   }
   case PM4ItOpcode::EventWriteEos: {
    need(sizeof(PM4CmdEventWriteEos));auto* p=reinterpret_cast<const PM4CmdEventWriteEos*>(h);
    check(p->command==PM4CmdEventWriteEos::Command::SignalFence,"T853 unknown GDS initial contents");
    p->SignalFence([&](void* a,u64,u32 bytes){event(reinterpret_cast<u64>(a),bytes,true);});break;
   }
   case PM4ItOpcode::WriteData: {
    need(sizeof(PM4CmdWriteData));auto* p=reinterpret_cast<const PM4CmdWriteData*>(h);
    check((p->dst_sel==2 || p->dst_sel==5) && !p->wr_one_addr,"T853 unsupported WriteData");
    event(reinterpret_cast<u64>(p->Address<void*>()),p->Size(),true);break;
   }
   case PM4ItOpcode::WaitRegMem: {
    need(sizeof(PM4CmdWaitRegMem));auto* p=reinterpret_cast<const PM4CmdWaitRegMem*>(h);
    if(p->mem_space==PM4CmdWaitRegMem::MemSpace::Memory)event(reinterpret_cast<u64>(p->Address()),sizeof(u32),false);break;
   }
   case PM4ItOpcode::DmaData: {
    need(sizeof(PM4DmaData));auto* p=reinterpret_cast<const PM4DmaData*>(h);
    if(p->src_sel==DmaDataSrc::Memory || p->src_sel==DmaDataSrc::MemoryUsingL2)event(p->SrcAddress<u64>(),p->NumBytes(),false);
    if(p->dst_addr_lo!=0x3022c && (p->dst_sel==DmaDataDst::Memory || p->dst_sel==DmaDataDst::MemoryUsingL2)) {
     check(cap.contains(p->DstAddress<u64>(),p->NumBytes()),"T853 absent asynchronous DMA output requires ordering proof");event(p->DstAddress<u64>(),p->NumBytes(),true);
    }break;
   }
   case PM4ItOpcode::SetBase: {
    need(sizeof(PM4CmdSetBase));auto* p=reinterpret_cast<const PM4CmdSetBase*>(h);if(p->base_index==PM4CmdSetBase::BaseIndex::DrawIndexIndirPatchTable)base=reinterpret_cast<u64>(p->Address<void*>());break;
   }
   case PM4ItOpcode::DispatchIndirect: {
    need(sizeof(PM4CmdDispatchIndirect));auto* p=reinterpret_cast<const PM4CmdDispatchIndirect*>(h);event(base+p->data_offset,sizeof(PM4CmdDispatchIndirect::GroupDimensions),false);break;
   }
   case PM4ItOpcode::IndexType: {
    need(sizeof(PM4CmdDrawIndexType));auto* p=reinterpret_cast<const PM4CmdDrawIndexType*>(h);index_bytes=p->index_type==0?2:4;break;
   }
   case PM4ItOpcode::DrawIndex2: {
    need(sizeof(PM4CmdDrawIndex2));auto* p=reinterpret_cast<const PM4CmdDrawIndex2*>(h);event(p->index_base_lo|(u64(p->index_base_hi)<<32),u64(p->index_count)*index_bytes,false);break;
   }
   // These packets do not introduce CP memory reads/writes in this renderer.
   // Shader accesses remain enforced by unmodified video_core; no GPU read is suppressed.
   case PM4ItOpcode::Nop:case PM4ItOpcode::SetContextReg:case PM4ItOpcode::SetShReg:
   case PM4ItOpcode::SetUconfigReg:case PM4ItOpcode::SetConfigReg:
   case PM4ItOpcode::AcquireMem:case PM4ItOpcode::DrawIndexAuto:case PM4ItOpcode::DispatchDirect:
   case PM4ItOpcode::NumInstances:break;
   default:std::fprintf(stderr,"T853_STOP packet=0x%llx opcode=0x%x unknown_memory_semantics\n",packet,u32(opcode));check(false,"T853 memory semantics not proved");
   }
   i+=n;
  }
 }
 return out;
}
