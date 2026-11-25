/* SPDX-License-Identifier: MIT */
#pragma once
#include "t8_cp_dma_write.h"
#include "t8_generation_download.h"
namespace T8 {
/* Pending packets remain idle while yielding. GPU-backed publication runs as
 * an exclusive generation copy through its last write, cache update and IRQ.
 * A direct/no-GPU packet instead uses the ordinary writer interval. */
class CpCompletion:public CpDmaWrite {
 std::atomic<bool> ready{},published{};
public:
 CpCompletion(uint64_t a,uint32_t n,const char*label):CpDmaWrite(a,0,n,label){}
 void MarkReady(){ready.store(true,std::memory_order_release);}
 bool Ready()const{return ready.load(std::memory_order_acquire);}
 void MarkPublished(){published.store(true,std::memory_order_release);}
 bool Done()const{return published.load(std::memory_order_acquire);}
};
}
