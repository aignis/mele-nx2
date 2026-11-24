// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <vk_mem_alloc.h>
#include "lift_vma_json.h"
extern "C" void t8_vma_json_init(VmaAllocator,int budget_extension,VmaAllocatorCreateFlags,const char *directory);
extern "C" void t8_vma_json_detach(VmaAllocator);
extern "C" int t8_vma_json_oom(VmaAllocator,uint64_t requested,VkResult);
