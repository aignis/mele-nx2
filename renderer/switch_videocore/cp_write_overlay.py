# SPDX-License-Identifier: GPL-3.0-or-later
# CP guest stores share the T37/T40 normalized byte reservation.
# GPU completion precedes publication. IRQ callbacks run after lease release.
def generate(root):
    p=root/'src/video_core/amdgpu/liverpool.cpp'
    text=p.read_text()
    for line in ['                    if(rasterizer)rasterizer->InvalidateMemory(T8::GuestOffset(address),num_bytes);','                        if(rasterizer)rasterizer->InvalidateMemory(T8::GuestOffset(address),num_bytes);','                    if(rasterizer)rasterizer->InvalidateMemory(write_data->Address<VAddr>(),data_size);']:
        assert text.count('\n'+line+'\n')==1
        text=text.replace('\n'+line+'\n','\n')
    needle='                    rasterizer->ProcessDownloadImages();'
    assert text.count(needle)==4
    text=text.replace(needle,needle+'\n#ifndef T46_SKIP_COMPLETION_WAIT\n                    rasterizer->Finish();\n#endif')
    needle='''            if (rasterizer) {
                rasterizer->ProcessDownloadImages();
            }
            release_mem->SignalFence('''
    assert text.count(needle)==2
    text=text.replace(needle,'''            if (rasterizer) {
                rasterizer->ProcessDownloadImages();
#ifndef T46_SKIP_COMPLETION_WAIT
                rasterizer->Finish();
#endif
            }
            if (release_mem->data_sel.Value()>=DataSelect::Data32Low && release_mem->data_sel.Value()<=DataSelect::PerfCounter)
                T8::CpPrepareGuestWrite(rasterizer,release_mem->Address<void*>(),release_mem->data_sel.Value()==DataSelect::Data32Low?4:8);
            release_mem->SignalFence(''')
    assert text.count('[](void* address, u64 data, u32 num_bytes) {')==2
    text=text.replace('[](void* address, u64 data, u32 num_bytes) {','[this](void* address, u64 data, u32 num_bytes) {')
    eos='''                    auto* memory = Core::Memory::Instance();
                    if (!memory->TryWriteBacking(address, &data, num_bytes)) {
                        memcpy(address, &data, num_bytes);
                    }'''
    eop='''                        auto* memory = Core::Memory::Instance();
                        if (!memory->TryWriteBacking(address, &data, num_bytes)) {
                            memcpy(address, &data, num_bytes);
                        }'''
    assert text.count(eos)==2 and text.count(eop)==2
    text=text.replace(eos,'                    T8::CpPublishGuestWrite(rasterizer,address,num_bytes,"eos",[&]{\n'+eos+'\n                    });')
    text=text.replace(eop,'                        T8::CpPublishGuestWrite(rasterizer,address,num_bytes,"eop",[&]{\n'+eop+'\n                        });')
    needle='''                        for (s32 i = 0; i < num_counter_pairs; ++i, results += 2) {
                            *results = pixel_counter | OcclusionCounterValidMask;
                        }'''
    assert text.count(needle)==2
    text=text.replace(needle,'''#ifndef T46_SKIP_COMPLETION_WAIT
                        if(rasterizer)rasterizer->Finish();
#endif
                        T8::CpPrepareGuestWrite(rasterizer,results,(num_counter_pairs-1)*16+8);
                        T8::CpGuestWrite(results,(num_counter_pairs-1)*16+8,"occlusion",[&]{
'''+needle+'''\n                        });''')
    needle='                        *event_eos->Address() = value;';assert text.count(needle)==2
    text=text.replace(needle,'                        T8::CpPrepareGuestWrite(rasterizer,event_eos->Address(),sizeof(value));\n                        T8::CpGuestStore(event_eos->Address(),value,"eos-gds");')
    needle='''            memcpy(dump_const->Address<void*>(),
                   cblock.constants_heap.data() + dump_const->Offset(), dump_const->Size());'''
    assert text.count(needle)==2
    text=text.replace(needle,'''            T8::CpGuestCopy(dump_const->Address<void*>(),
                   cblock.constants_heap.data() + dump_const->Offset(), dump_const->Size(),"ce-dump");''')
    needle='                    std::memcpy(address, write_data->data, data_size);';assert text.count(needle)==2
    text=text.replace(needle,'                    T8::CpPublishGuestWrite(rasterizer,address,data_size,"gfx-write-data",[&]{std::memcpy(address,write_data->data,data_size);});')
    needle='                std::memcpy(write_data->Address<void*>(), write_data->data, data_size);';assert text.count(needle)==2
    text=text.replace(needle,'                T8::CpGuestCopy(write_data->Address<void*>(),write_data->data,data_size,"asc-write-data");')
    for yield_name,spaces in [('YIELD_GFX()',20),('YIELD_ASC(vqid)',16)]:
        indent=' '*spaces
        needle=indent+'''while (!mem_semaphore->Signaled()) {
'''+indent+'    '+yield_name+''';
'''+indent+'''}
'''+indent+'mem_semaphore->Decrement();'
        assert text.count(needle)==2
        text=text.replace(needle,indent+'while (!mem_semaphore->TryDecrement()) {\n'+indent+'    '+yield_name+';\n'+indent+'}')
    needle='''            *queue.read_addr += next_dw_off;
            *queue.read_addr %= queue.ring_size_dw;'''
    assert text.count(needle)==2
    text=text.replace(needle,'''            T8::CpGuestWrite(queue.read_addr,sizeof(*queue.read_addr),"asc-read-pointer",[&]{
'''+needle+'''\n            });''')
    needle='''                    rasterizer->CopyBuffer(dst, gds_index, num_dwords * sizeof(u32), false, true);'''
    assert text.count(needle)==2
    text=text.replace(needle,needle+'\n                    rasterizer->GetBufferCache().ReadMemory(dst,num_dwords*sizeof(u32));')
    p.write_text('#include "t8_cp_guest_write.h"\n'+text)
    p=root/'include/video_core/amdgpu/pm4_cmds.h';text=p.read_text()
    for ty,value,route in [('u32','DataDWord()','release32'),('u64','DataQWord()','release64'),('u64','GetGpuClock64()','release-clock'),('u64','GetGpuPerfCounter()','release-perf')]:
        needle='*Address<'+ty+'*>() = '+value+';';assert text.count(needle)==2
        text=text.replace(needle,'T8::CpGuestStore(Address<'+ty+'*>(),'+value+',"'+route+'");')
    needle='''    void Decrement() const {
        *Address<u64*>() -= 1;
    }'''
    assert text.count(needle)==2
    text=text.replace(needle,'''    bool TryDecrement() const {
        auto* ptr=Address<u64*>();bool consumed=false;
        T8::CpGuestWrite(ptr,sizeof(*ptr),"semaphore-consume",[&]{
            if(*ptr){--*ptr;consumed=true;}
        });
        return consumed;
    }''')
    for needle,replacement in [('*ptr += 1;','T8::CpGuestWrite(ptr,sizeof(*ptr),"semaphore-increment",[&]{*ptr+=1;});'),('*ptr = 1;','T8::CpGuestStore(ptr,u64{1},"semaphore-write");')]:
        assert text.count(needle)==2;text=text.replace(needle,replacement)
    p.write_text('#include "t8_cp_guest_write.h"\n'+text)
    p=root/'src/video_core/buffer_cache/buffer_cache.cpp';text=p.read_text()
    needle='            std::fill(buffer, buffer + num_bytes / sizeof(u32), value);';assert text.count(needle)==2
    text=text.replace(needle,'            T8::CpGuestWrite(buffer,num_bytes,"host-fill",[&]{'+needle.strip()+'});')
    for cast in ['std::bit_cast','T8::GuestCast']:
        needle='            memcpy('+cast+'<void*>(dst), '+cast+'<void*>(src), num_bytes);';assert text.count(needle)==1
        text=text.replace(needle,'            T8::CpGuestCopy('+cast+'<void*>(dst),'+cast+'<void*>(src),num_bytes,"host-copy");')
    p.write_text('#include "t8_cp_guest_write.h"\n'+text)
