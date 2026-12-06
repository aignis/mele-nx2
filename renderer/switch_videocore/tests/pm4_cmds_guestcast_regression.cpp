// SPDX-License-Identifier: GPL-3.0-or-later
// Directed regression for AmdGpu::PM4Cmd* T8::GuestCast translation with non-zero T8::guest_base.

#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdexcept>

#include "common/assert.h"
#undef ASSERT
#define ASSERT(_a_)                                                                                \
    do {                                                                                           \
        if (!(_a_)) {                                                                              \
            std::fprintf(stderr, "ASSERT failed\n");                                               \
            std::abort();                                                                          \
        }                                                                                          \
    } while (false)
#undef UNREACHABLE_MSG
#define UNREACHABLE_MSG(...)                                                                       \
    do {                                                                                           \
        std::fprintf(stderr, "UNREACHABLE\n");                                                     \
        std::abort();                                                                              \
    } while (false)

#include "video_core/amdgpu/pm4_cmds.h"

namespace Libraries::Kernel {
u64 PS4_SYSV_ABI sceKernelGetTscFrequency() {
    return 1000000ULL;
}
u64 PS4_SYSV_ABI sceKernelReadTsc() {
    return 0ULL;
}
} // namespace Libraries::Kernel

namespace Libraries::GnmDriver {
u32 PS4_SYSV_ABI sceGnmGetGpuCoreClockFrequency() {
    return 1000000U;
}
} // namespace Libraries::GnmDriver

namespace {

void Require(bool cond, const char* msg) {
    if (!cond) {
        std::fprintf(stderr, "FAIL: %s\n", msg);
        std::abort();
    }
}

template <typename T>
T* ArenaPtr(std::uint8_t* base, std::uint64_t off) {
    return reinterpret_cast<T*>(base + off);
}

template <typename Cmd>
Cmd ZeroCmd() {
    std::array<std::uint8_t, sizeof(Cmd)> raw{};
    return std::bit_cast<Cmd>(raw);
}

} // namespace

int main() {
    alignas(64) std::array<std::uint8_t, 0x10000> arena{};
    T8::guest_base = arena.data();
    T8::guest_size = arena.size();
    Require(reinterpret_cast<std::uintptr_t>(T8::guest_base) != 0, "guest_base must be non-zero");

    // 1. Read accessors (PM4CmdWaitRegMem, PM4CmdCondExec, PM4CmdCopyData::SrcAddress, PM4CmdDmaData::SrcAddress)
    {
        constexpr std::uint64_t poll_off = 0x1200;
        *ArenaPtr<u32>(arena.data(), poll_off) = 0xCAFEBABEu;

        auto wait_cmd = ZeroCmd<AmdGpu::PM4CmdWaitRegMem>();
        wait_cmd.mem_space.Assign(AmdGpu::PM4CmdWaitRegMem::MemSpace::Memory);
        wait_cmd.function.Assign(AmdGpu::PM4CmdWaitRegMem::Function::Equal);
        wait_cmd.poll_addr_lo.Assign(static_cast<u32>(poll_off >> 2));
        wait_cmd.poll_addr_hi = 0;
        wait_cmd.ref = 0xCAFEBABEu;
        wait_cmd.mask = 0xFFFFFFFFu;
        Require(wait_cmd.Address<u32*>() == ArenaPtr<u32>(arena.data(), poll_off),
                "PM4CmdWaitRegMem::Address pointer mismatch");
        Require(wait_cmd.Test({}), "PM4CmdWaitRegMem::Test failed with non-zero guest_base");

        constexpr std::uint64_t bool_off = 0x1300;
        *ArenaPtr<bool>(arena.data(), bool_off) = true;
        auto cond_cmd = ZeroCmd<AmdGpu::PM4CmdCondExec>();
        cond_cmd.bool_addr_lo.Assign(static_cast<u32>(bool_off >> 2));
        cond_cmd.bool_addr_hi.Assign(0);
        Require(cond_cmd.Address() == ArenaPtr<bool>(arena.data(), bool_off),
                "PM4CmdCondExec::Address pointer mismatch");
        Require(*cond_cmd.Address() == true, "PM4CmdCondExec dereference mismatch");

        constexpr std::uint64_t src_off = 0x1400;
        *ArenaPtr<u32>(arena.data(), src_off) = 0x12345678u;
        auto copy_cmd = ZeroCmd<AmdGpu::PM4CmdCopyData>();
        copy_cmd.src_addr_lo = static_cast<u32>(src_off);
        copy_cmd.src_addr_hi = 0;
        Require(copy_cmd.SrcAddress<const u32*>() == ArenaPtr<const u32>(arena.data(), src_off),
                "PM4CmdCopyData::SrcAddress pointer mismatch");
        Require(*copy_cmd.SrcAddress<const u32*>() == 0x12345678u,
                "PM4CmdCopyData::SrcAddress read mismatch");

        auto dma_cmd = ZeroCmd<AmdGpu::PM4DmaData>();
        dma_cmd.src_addr_lo = static_cast<u32>(src_off);
        dma_cmd.src_addr_hi = 0;
        Require(dma_cmd.SrcAddress<const u32*>() == ArenaPtr<const u32>(arena.data(), src_off),
                "PM4CmdDmaData::SrcAddress pointer mismatch");
    }

    // 2. Write accessors (PM4CmdWriteData, PM4CmdMemSemaphore, PM4CmdEventWriteEos, PM4CmdReleaseMem, Copy/Dma Dst)
    {
        constexpr std::uint64_t write_off = 0x2000;
        auto write_cmd = ZeroCmd<AmdGpu::PM4CmdWriteData>();
        write_cmd.Address(write_off);
        Require(write_cmd.Address<u64>() == write_off,
                "PM4CmdWriteData::Address<u64> must preserve guest offset");
        auto* write_ptr = write_cmd.Address<u32*>();
        Require(write_ptr == ArenaPtr<u32>(arena.data(), write_off),
                "PM4CmdWriteData::Address<u32*> pointer mismatch");
        *write_ptr = 0xDEADBEEFu;
        Require(*ArenaPtr<u32>(arena.data(), write_off) == 0xDEADBEEFu,
                "PM4CmdWriteData write did not land in guest arena");

        constexpr std::uint64_t sem_off = 0x2100;
        *ArenaPtr<u64>(arena.data(), sem_off) = 0;
        auto sem_cmd = ZeroCmd<AmdGpu::PM4CmdMemSemaphore>();
        sem_cmd.addr_lo.Assign(static_cast<u32>(sem_off >> 3));
        sem_cmd.addr_hi.Assign(0);
        sem_cmd.signal_type.Assign(AmdGpu::PM4CmdMemSemaphore::SignalType::Write);
        sem_cmd.Signal();
        Require(sem_cmd.Signaled(), "PM4CmdMemSemaphore::Signal(Write) failed");
        sem_cmd.signal_type.Assign(AmdGpu::PM4CmdMemSemaphore::SignalType::Increment);
        sem_cmd.Signal();
        Require(*ArenaPtr<u64>(arena.data(), sem_off) == 2,
                "PM4CmdMemSemaphore::Signal(Increment) failed");
        sem_cmd.Decrement();
        Require(*ArenaPtr<u64>(arena.data(), sem_off) == 1,
                "PM4CmdMemSemaphore::Decrement failed");

        constexpr std::uint64_t eos_off = 0x2200;
        auto eos_cmd = ZeroCmd<AmdGpu::PM4CmdEventWriteEos>();
        eos_cmd.address_lo = static_cast<u32>(eos_off);
        eos_cmd.address_hi.Assign(0);
        *eos_cmd.Address<u32*>() = 0xA5A55A5Au;
        Require(*ArenaPtr<u32>(arena.data(), eos_off) == 0xA5A55A5Au,
                "PM4CmdEventWriteEos::Address write mismatch");

        constexpr std::uint64_t rel_off = 0x2300;
        auto rel_cmd = ZeroCmd<AmdGpu::PM4CmdReleaseMem>();
        rel_cmd.address_lo = static_cast<u32>(rel_off);
        rel_cmd.address_hi = 0;
        Require(rel_cmd.Address<u64>() == rel_off,
                "PM4CmdReleaseMem::Address<u64> must preserve guest offset");
        *rel_cmd.Address<u64*>() = 0x0102030405060708ULL;
        Require(*ArenaPtr<u64>(arena.data(), rel_off) == 0x0102030405060708ULL,
                "PM4CmdReleaseMem::Address<u64*> write mismatch");

        constexpr std::uint64_t dst_off = 0x2400;
        auto copy_dst = ZeroCmd<AmdGpu::PM4CmdCopyData>();
        copy_dst.dst_addr_lo = static_cast<u32>(dst_off);
        copy_dst.dst_addr_hi = 0;
        *copy_dst.DstAddress<u32*>() = 0x778899AAu;
        Require(*ArenaPtr<u32>(arena.data(), dst_off) == 0x778899AAu,
                "PM4CmdCopyData::DstAddress write mismatch");

        auto dma_dst = ZeroCmd<AmdGpu::PM4DmaData>();
        dma_dst.dst_addr_lo = static_cast<u32>(dst_off + 4);
        dma_dst.dst_addr_hi = 0;
        *dma_dst.DstAddress<u32*>() = 0x11223344u;
        Require(*ArenaPtr<u32>(arena.data(), dst_off + 4) == 0x11223344u,
                "PM4CmdDmaData::DstAddress write mismatch");
    }

    // 3. Indirect accessors (PM4CmdIndirectBuffer, PM4CmdSetBase, PM4CmdDispatchIndirectMec)
    {
        constexpr std::uint64_t ib_off = 0x4000;
        auto* ib_words = ArenaPtr<u32>(arena.data(), ib_off);
        ib_words[0] = 0xC0011000u;
        ib_words[1] = 0x00000042u;

        auto ib_cmd = ZeroCmd<AmdGpu::PM4CmdIndirectBuffer>();
        ib_cmd.ibase_lo = static_cast<u32>(ib_off);
        ib_cmd.ibase_hi.Assign(0);
        auto* ib_ptr = ib_cmd.Address<u32>();
        Require(ib_ptr == ib_words, "PM4CmdIndirectBuffer::Address pointer mismatch");
        Require(ib_ptr[0] == 0xC0011000u && ib_ptr[1] == 0x00000042u,
                "PM4CmdIndirectBuffer indirect read mismatch");

        constexpr std::uint64_t base_off = 0x4400;
        *ArenaPtr<u32>(arena.data(), base_off) = 0x55667788u;
        auto set_base = ZeroCmd<AmdGpu::PM4CmdSetBase>();
        set_base.base_index.Assign(AmdGpu::PM4CmdSetBase::BaseIndex::DrawIndexIndirPatchTable);
        set_base.address0 = static_cast<u32>(base_off);
        set_base.address1 = 0;
        Require(set_base.Address<u32*>() == ArenaPtr<u32>(arena.data(), base_off),
                "PM4CmdSetBase::Address pointer mismatch");
        Require(*set_base.Address<u32*>() == 0x55667788u,
                "PM4CmdSetBase indirect read mismatch");

        constexpr std::uint64_t disp_off = 0x4800;
        auto* dims = ArenaPtr<AmdGpu::PM4CmdDispatchIndirect::GroupDimensions>(arena.data(), disp_off);
        dims->dim_x = 4;
        dims->dim_y = 2;
        dims->dim_z = 1;
        auto disp_cmd = ZeroCmd<AmdGpu::PM4CmdDispatchIndirectMec>();
        disp_cmd.address0 = static_cast<u32>(disp_off);
        disp_cmd.address1 = 0;
        auto* got_dims = disp_cmd.Address<AmdGpu::PM4CmdDispatchIndirect::GroupDimensions*>();
        Require(got_dims == dims && got_dims->dim_x == 4 && got_dims->dim_y == 2 && got_dims->dim_z == 1,
                "PM4CmdDispatchIndirectMec::Address mismatch");
    }

    // 4. Null and out-of-range guards
    {
        auto null_ib = ZeroCmd<AmdGpu::PM4CmdIndirectBuffer>();
        null_ib.ibase_lo = 0;
        null_ib.ibase_hi.Assign(0);
        Require(null_ib.Address<u32>() == nullptr,
                "PM4CmdIndirectBuffer zero address must return nullptr");

        auto oob_ib = ZeroCmd<AmdGpu::PM4CmdIndirectBuffer>();
        oob_ib.ibase_lo = static_cast<u32>(arena.size() + 0x100);
        oob_ib.ibase_hi.Assign(0);
        bool threw = false;
        try {
            (void)oob_ib.Address<u32>();
        } catch (const std::runtime_error&) {
            threw = true;
        }
        Require(threw, "Out-of-range guest address must throw std::runtime_error");
    }

    std::printf("PASS: pm4_cmds_guestcast_regression\n");
    return 0;
}
