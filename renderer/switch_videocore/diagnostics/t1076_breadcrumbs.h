// SPDX-License-Identifier: GPL-2.0-or-later
// T1076 persistent GPU breadcrumb ring (pure logic, no Vulkan, host-testable).
//
// Model
//  * Every marked GPU operation (compute dispatch, render pass) gets a 32 bit
//    sequence number inside a generation (it wraps; `first` itself means
//    "nothing confirmed"). The CPU writes one table row per operation; the GPU
//    writes the sequence number of the last operation whose completion it
//    observed into `Marker::confirmed` (host visible, host coherent memory,
//    written with vkCmdFillBuffer behind a full barrier and made host-visible
//    with a HOST dependency).
//  * A row is reused only when its previous occupant is already confirmed.
//    Otherwise the new operation is NOT recorded and `dropped` grows: an
//    in-flight row is never overwritten.
//  * The fatal extraction only reads atomics, the mapped marker word and the
//    static table. It never waits for the GPU, takes no lock and allocates
//    nothing. Rows are validated with a seqlock (`Row::stamp`): a row being
//    written or already overwritten is reported as such, never as data.
//  * The report names the last CONFIRMED operation and the SUSPECT WINDOW
//    (confirmed+1 .. latest recorded). The window is a bound, not a proof:
//    unmarked work (copies, uploads, individual draws inside a pass, driver
//    work) between two markers belongs to the window too.
#pragma once
#include "t1125_dispatch.h"
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <type_traits>

namespace T1076 {

constexpr uint32_t Capacity = 4096;  // power of two, static storage (~1 MiB)
static_assert((Capacity & (Capacity - 1)) == 0, "Capacity must be a power of two");
constexpr unsigned MaxRes = 8;
constexpr unsigned WindowRows = 128;
constexpr uint32_t Magic = 0x36373154u;  // "T176"

enum Kind : uint32_t { KindNone = 0, KindDispatch = 1, KindDispatchIndirect = 2, KindRenderPass = 3, KindDispatchReady = 4 };

inline const char* KindName(uint32_t k) {
    switch (k) {
    case KindDispatch: return "dispatch";
    case KindDispatchReady: return "dispatch_ready";
    case KindDispatchIndirect: return "dispatch_indirect";
    case KindRenderPass: return "render_pass";
    default: return "unknown";
    }
}

struct Res {
    uint64_t handle, offset, range;
};

struct Op {
    uint32_t kind;
    uint32_t draws;   // render pass: draws recorded in the pass
    uint32_t dim[3];  // dispatch: group counts; indirect: {args_size, args_offset, 0}
    uint32_t nres;
    uint32_t ud0;       // packed push constant at byte 16
    uint8_t offsets[4]; // packed push constant at byte 80
    uint64_t submit;  // scheduler tick of the command buffer being recorded
    uint64_t queue;   // VkQueue handle
    uint64_t gfx;     // pass: pixel shader hash seen (0 = several / none)
    uint64_t cs;      // compute shader hash
    Res res[MaxRes];  // buffer bindings (handle, offset, range); imported arena offset == guest address
};

// Lives in host visible, host coherent, GPU-written memory.
struct Marker {
    uint32_t magic;
    uint32_t gen;
    uint32_t confirmed;  // GPU: sequence of the last operation known complete
    uint32_t pad;
};

// The row payload (timestamp + Op) is stored as lock-free atomic 64 bit words.
// Plain (non-atomic) payload fields would be a data race (UB) between the
// producer reusing a row and the fatal reader, and validating the stamp after
// a plain copy would not repair that. With atomic words every access is
// race-free; the seqlock only decides whether the snapshot is consistent.
// Protocol (no standalone fences, so ThreadSanitizer models it exactly):
//   writer: stamp=0 (relaxed); payload words stored with RELEASE (each one
//           orders the stamp=0 store before itself); stamp=want (release).
//   reader: s1=stamp (acquire); payload words loaded with ACQUIRE (if one
//           returns a value of a later write, that write's stamp=0 is
//           visible to the s2 load); s2=stamp (relaxed); accept iff s1==s2==want.
static_assert(std::is_trivially_copyable<Op>::value, "Op is copied word by word");
static_assert(sizeof(Op) % sizeof(uint64_t) == 0, "Op must be a whole number of 64 bit words");
static_assert(alignof(Op) <= alignof(uint64_t), "Op words are copied through uint64_t");
static_assert(std::atomic<uint64_t>::is_always_lock_free, "the ring needs lock-free 64 bit atomics");

constexpr size_t OpWords = sizeof(Op) / sizeof(uint64_t);
constexpr size_t PayloadWords = 1 + OpWords;  // word 0 = ns, words 1.. = Op

struct Row {
    std::atomic<uint64_t> stamp;  // (gen << 32) | seq; 0 = empty or being written; stored last
    std::atomic<uint64_t> w[PayloadWords];
};

inline int32_t Dist(uint32_t a, uint32_t b) { return static_cast<int32_t>(a - b); }

class Recorder {
public:
    // User-provided on purpose: with a constexpr constructor the compiler would
    // emit the 1 MiB of zeroed atomics into .data (bigger NRO); a dynamic
    // initialisation keeps `g_ring` in .bss exactly as before the atomic rows.
    Recorder() noexcept {}

    Row rows[Capacity];
    Marker* marker = nullptr;          // set by Attach
    uint32_t gen = 0;
    uint32_t first = 0;                // sequence before the first operation
    std::atomic<uint32_t> latest{0};   // last recorded sequence (== first when none)
    std::atomic<uint64_t> recorded{0};
    std::atomic<uint64_t> dropped{0};  // not recorded because the slot was still in flight
    std::atomic<uint64_t> foreign{0};  // operations of schedulers that do not own the ring
    std::atomic<bool> armed{false};
    std::atomic<int> optin{-1};        // -1 not evaluated, 0 no enable file, 1 enable file present
    std::atomic<int32_t> attach_rc{0}; // VkResult-like code of the marker allocation (0 = ok)
    std::atomic<uint32_t> mem_type{0}; // memory type index of the marker buffer

    // `first_seq` exists so tests can start close to the 32 bit wrap.
    void Attach(Marker* m, uint32_t generation, uint32_t first_seq = 0) {
        marker = m;
        gen = generation;
        first = first_seq;
        m->magic = Magic;
        m->gen = generation;
        m->pad = 0;
        __atomic_store_n(&m->confirmed, first_seq, __ATOMIC_RELEASE);
        latest.store(first_seq, std::memory_order_release);
        armed.store(true, std::memory_order_release);
    }

    uint32_t Confirmed() const { return __atomic_load_n(&marker->confirmed, __ATOMIC_ACQUIRE); }

    // Single producer (callers serialise). True: recorded, `out_seq` is the
    // sequence the GPU marker must carry. False: not recorded (slot still in
    // flight); the caller must not emit a GPU marker.
    bool Record(const Op& op, uint64_t now_ns, uint32_t& out_seq) {
        out_seq = 0;
        const uint32_t s = latest.load(std::memory_order_relaxed) + 1;  // wraps naturally
        Row& r = rows[s & (Capacity - 1)];
        const uint64_t old = r.stamp.load(std::memory_order_acquire);
        if (old != 0 && Dist(Confirmed(), uint32_t(old)) < 0) {
            dropped.fetch_add(1, std::memory_order_relaxed);
            return false;
        }
        // Seqlock write: invalidate, payload (atomic words), publish.
        uint64_t buf[PayloadWords];
        buf[0] = now_ns;
        std::memcpy(buf + 1, &op, sizeof(Op));
        r.stamp.store(0, std::memory_order_relaxed);
        for (size_t i = 0; i < PayloadWords; ++i) r.w[i].store(buf[i], std::memory_order_release);
        r.stamp.store((uint64_t(gen) << 32) | s, std::memory_order_release);
        latest.store(s, std::memory_order_release);
        recorded.fetch_add(1, std::memory_order_relaxed);
        out_seq = s;
        return true;
    }

    enum class RowState { Ok, Incomplete, Overwritten };

    // Seqlock read of the row for `seq`; `found` receives the sequence seen.
    RowState Read(uint32_t seq, Op& out_op, uint64_t& out_ns, uint32_t* found = nullptr) const {
        const Row& r = rows[seq & (Capacity - 1)];
        const uint64_t want = (uint64_t(gen) << 32) | seq;
        const uint64_t s1 = r.stamp.load(std::memory_order_acquire);
        if (found) *found = uint32_t(s1);
        if (s1 == 0) return RowState::Incomplete;
        if (s1 != want) return RowState::Overwritten;
        // Seqlock read (see the protocol above). The local buffer is only
        // used when both stamp loads returned `want`.
        uint64_t buf[PayloadWords];
        for (size_t i = 0; i < PayloadWords; ++i) buf[i] = r.w[i].load(std::memory_order_acquire);
        const uint64_t s2 = r.stamp.load(std::memory_order_relaxed);
        if (found) *found = uint32_t(s2);
        if (s2 != want) return s2 == 0 ? RowState::Incomplete : RowState::Overwritten;
        out_ns = buf[0];
        std::memcpy(&out_op, buf + 1, sizeof(Op));
        return RowState::Ok;
    }
};

// One line per row. `tag` is a short role name (confirmed / window / tail_unordered).
inline int FormatRow(char* out, size_t cap, const char* tag, const Recorder& rec, uint32_t seq) {
    Op op{};
    uint64_t ns = 0;
    uint32_t found = 0;
    const auto st = rec.Read(seq, op, ns, &found);
    if (st != Recorder::RowState::Ok) {
        return std::snprintf(out, cap, "T1076_ROW role=%s id=%u:%u status=%s found_seq=%u\n", tag, rec.gen, seq,
                             st == Recorder::RowState::Incomplete ? "incomplete" : "overwritten", found);
    }
    char res[MaxRes * 56 + 8];
    size_t used = 0;
    res[0] = 0;
    for (unsigned i = 0; i < op.nres && i < MaxRes; ++i) {
        const int n = std::snprintf(res + used, sizeof res - used, "%s%llx:%llx+%llx", i ? "," : "",
                                    (unsigned long long)op.res[i].handle, (unsigned long long)op.res[i].offset,
                                    (unsigned long long)op.res[i].range);
        if (n < 0 || used + size_t(n) >= sizeof res) break;
        used += size_t(n);
    }
    char push[80]{};
    if ((op.kind == KindDispatch || op.kind == KindDispatchReady) && op.cs == T1125::Target) {
        std::snprintf(push, sizeof(push), " ud6=%u adjust=%u,%u,%u", op.ud0,
                      op.offsets[0], op.offsets[1], op.offsets[2]);
    }
    return std::snprintf(out, cap,
                         "T1076_ROW role=%s id=%u:%u status=ok kind=%s submit=%llu queue=%llx draws=%u dim=%u,%u,%u "
                         "gfx=%016llx cs=%016llx ns=%llu res=%s%s\n",
                         tag, rec.gen, seq, KindName(op.kind), (unsigned long long)op.submit,
                         (unsigned long long)op.queue, op.draws, op.dim[0], op.dim[1], op.dim[2],
                         (unsigned long long)op.gfx, (unsigned long long)op.cs, (unsigned long long)ns, res, push);
}

// Fatal extraction: no locks, no allocation, no GPU wait. `emit(text, len)`.
template <class Emit>
void Dump(const Recorder& rec, Emit emit) {
    char line[704];
    auto put = [&](int n) {
        if (n > 0 && n < int(sizeof line)) emit(line, n);
    };
    if (!rec.armed.load(std::memory_order_acquire) || !rec.marker) {
        put(std::snprintf(line, sizeof line, "T1076_STATE armed=0 optin=%d attach_rc=%d foreign=%llu\n",
                          rec.optin.load(), int(rec.attach_rc.load()),
                          (unsigned long long)rec.foreign.load(std::memory_order_relaxed)));
        return;
    }
    const uint32_t latest = rec.latest.load(std::memory_order_acquire);
    const uint32_t conf = rec.Confirmed();
    const bool marker_valid = rec.marker->magic == Magic && rec.marker->gen == rec.gen;
    // The GPU cannot have confirmed more than the CPU recorded (nor less than `first`).
    const bool out_of_range = Dist(conf, latest) > 0 || Dist(conf, rec.first) < 0;
    const bool valid = marker_valid && !out_of_range;
    const uint32_t in_flight = valid ? uint32_t(Dist(latest, conf)) : 0;
    put(std::snprintf(line, sizeof line,
                      "T1076_STATE armed=1 attach_rc=%d mem_type=%u gen=%u capacity=%u marker_valid=%u confirmed_out_of_range=%u confirmed=%u "
                      "latest=%u first=%u in_flight=%u recorded=%llu dropped=%llu foreign=%llu "
                      "note=window_is_a_bound_not_proof\n",
                      int(rec.attach_rc.load()), rec.mem_type.load(), rec.gen, Capacity, unsigned(marker_valid), unsigned(out_of_range), conf, latest, rec.first,
                      in_flight, (unsigned long long)rec.recorded.load(std::memory_order_relaxed),
                      (unsigned long long)rec.dropped.load(std::memory_order_relaxed),
                      (unsigned long long)rec.foreign.load(std::memory_order_relaxed)));
    if (!valid) {
        // Cannot order against the GPU: show the newest rows, unconfirmed.
        const uint32_t total = uint32_t(Dist(latest, rec.first));
        const uint32_t n = total < WindowRows ? total : WindowRows;
        for (uint32_t i = 0; i < n; ++i) put(FormatRow(line, sizeof line, "tail_unordered", rec, latest - i));
        return;
    }
    if (conf == rec.first) {
        put(std::snprintf(line, sizeof line, "T1076_CONFIRMED none=1\n"));
    } else {
        put(FormatRow(line, sizeof line, "confirmed", rec, conf));
    }
    const uint32_t n = in_flight < WindowRows ? in_flight : WindowRows;
    for (uint32_t i = 1; i <= n; ++i) put(FormatRow(line, sizeof line, "window", rec, conf + i));
    if (in_flight > n)
        put(std::snprintf(line, sizeof line, "T1076_WINDOW_TRUNCATED shown=%u in_flight=%u\n", n, in_flight));
}

inline Recorder g_ring;  // single process-wide ring (static storage)

}  // namespace T1076
