// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "t8_oom_diag.h"
enum T8BufferFailure { T8_BUFFER_VMA_FAILURE, T8_BUFFER_BDA_ZERO };
extern "C" void t8_buffer_diag_init(VmaAllocator, VkDevice, int, VmaAllocatorCreateFlags,
                                     PFN_vkGetDeviceBufferMemoryRequirements);
[[noreturn]] void t8_buffer_fatal(VmaAllocator, const VkBufferCreateInfo*,
                                const VmaAllocationCreateInfo*, T8BufferFailure, VkResult);
