#!/usr/bin/env python3
"""EOS diagnostic only, applied after base54's existing EOP transform."""
def transform(text):
 switch,other=text.split('\n#else\n',1)
 switch='#include "t662_eos.h"\n'+switch
 start=switch.index('            case PM4ItOpcode::EventWriteEos: {')
 end=switch.index('            case PM4ItOpcode::EventWriteEop:',start)
 switch=switch[:start]+r'''            case PM4ItOpcode::EventWriteEos: {
                const auto packet = *reinterpret_cast<const PM4CmdEventWriteEos*>(header);
                T662::Count(packet.event_type.Value(),u32(packet.command.Value()));
                if(rasterizer)rasterizer->ProcessDownloadImages();
                const auto selected=T662::mode.load(std::memory_order_acquire);
                auto publish=[this, packet, selected] {
                    packet.SignalFence([this, selected](void* address,u64 data,u32 size) {
                        auto* memory=Core::Memory::Instance();
                        if(!memory->TryWriteBacking(address,&data,size))std::memcpy(address,&data,size);
                        std::atomic_thread_fence(std::memory_order_release);
                        if(rasterizer) {
                            const auto offset=T8::GuestOffset(address);
                            if(selected==T662::Deferred)
                                SendCommand<false>([this,offset,size]{rasterizer->InvalidateMemory(offset,size);});
                            else rasterizer->InvalidateMemory(offset,size);
                        }
                    });
                };
                if(packet.command==PM4CmdEventWriteEos::Command::GdsStore) {
                    ASSERT(packet.size==1);
                    if(rasterizer) {
                        auto& scheduler=rasterizer->GetScheduler();
                        // ReadDataFromGds owns a staging copy, barriers and invalidate.
                        // Never call it from the priority worker (it submits/waits).
                        T662::Drain(scheduler,[this]{rasterizer->Flush();});
                        { T8::Profile::FinishScope site{T8::Profile::FinishSite::Eop}; rasterizer->Finish(); }
                        const u32 value=rasterizer->ReadDataFromGds(packet.gds_index);
                        auto* address=packet.Address();
                        auto* memory=Core::Memory::Instance();
                        if(!memory->TryWriteBacking(address,&value,sizeof value))std::memcpy(address,&value,sizeof value);
                        std::atomic_thread_fence(std::memory_order_release);
                        rasterizer->InvalidateMemory(T8::GuestOffset(address),sizeof value);
                        ++T662::gds_sync;++T662::published;
                    } else ++T662::null_gds; // No GPU GDS exists; retain base54 no-write behavior.
                } else if(rasterizer) {
                    auto& scheduler=rasterizer->GetScheduler();
                    if(selected!=T662::Immediate) {
                        scheduler.EndRendering();
                        const vk::MemoryBarrier2 host_visibility{
                            .srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,
                            .srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,
                            .dstStageMask=vk::PipelineStageFlagBits2::eHost,
                            .dstAccessMask=vk::AccessFlagBits2::eHostRead};
                        scheduler.CommandBuffer().pipelineBarrier2(vk::DependencyInfo{
                            .memoryBarrierCount=1,.pMemoryBarriers=&host_visibility});
                    }
                    T662::Signal(selected,scheduler,[this]{rasterizer->Flush();},[this] {
                        T8::Profile::FinishScope site{T8::Profile::FinishSite::Eop};rasterizer->Finish();
                    },std::move(publish));
                } else {publish();++T662::published;}
                break;
            }
''' +switch[end:]
 return switch+'\n#else\n'+other
