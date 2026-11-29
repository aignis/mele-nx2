// T1076 host regression for the breadcrumb ring (pure logic).
// Build: g++ -std=c++17 -O1 -Wall -pthread -I<dir with t1076_breadcrumbs.h> ring_test.cpp -o ring_test
#include "t1076_breadcrumbs.h"

#include <atomic>

#include <chrono>
#include <cstdlib>
#include <malloc.h>
#include <new>
#include <string>
#include <thread>
#include <vector>

static unsigned g_news;
void* operator new(size_t n) {
    ++g_news;
    void* p = std::malloc(n);
    if (!p) throw std::bad_alloc();
    return p;
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }

static int g_fail;
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c);                              \
            ++g_fail;                                                                              \
        }                                                                                          \
    } while (0)

using namespace T1076;

static Recorder rec;  // ~1 MiB, static like the production ring
static Marker marker;

static Op MakeOp(uint32_t tag) {
    Op o{};
    o.kind = KindDispatch;
    o.dim[0] = tag;
    o.dim[1] = tag + 1;
    o.dim[2] = 1;
    o.submit = 1000 + tag;
    o.queue = 0xabc;
    o.cs = 0x932923548f1ull + tag;
    o.nres = 2;
    o.res[0] = {0x11, 0x40000000ull + tag, 0x100};
    o.res[1] = {0x11, 0x50000000ull, 0x2000};
    return o;
}

static void Reset(uint32_t first, uint32_t gen = 1) {
    for (auto& r : rec.rows) r.stamp.store(0);
    rec.recorded = 0;
    rec.dropped = 0;
    rec.foreign = 0;
    rec.armed = false;
    rec.Attach(&marker, gen, first);
}

static std::string DumpText() {
    std::string out;
    Dump(rec, [&](const char* t, int n) { out.append(t, size_t(n)); });
    return out;
}

static bool Has(const std::string& s, const char* what) { return s.find(what) != std::string::npos; }

static void TestCorrespondence() {
    Reset(0);
    for (uint32_t i = 1; i <= 10; ++i) {
        uint32_t s = 0;
        CHECK(rec.Record(MakeOp(i), i * 7, s));
        CHECK(s == i);
        Op op{};
        uint64_t ns = 0;
        CHECK(rec.Read(i, op, ns) == Recorder::RowState::Ok);
        CHECK(op.dim[0] == i && op.cs == 0x932923548f1ull + i && op.submit == 1000 + i && ns == i * 7);
    }
    marker.confirmed = 6;
    const std::string d = DumpText();
    CHECK(Has(d, "marker_valid=1"));
    CHECK(Has(d, "role=confirmed id=1:6 status=ok"));
    CHECK(Has(d, "role=window id=1:7 "));
    CHECK(Has(d, "role=window id=1:10 "));
    CHECK(!Has(d, "id=1:11 "));
    CHECK(Has(d, "in_flight=4"));
    CHECK(Has(d, "note=window_is_a_bound_not_proof"));
    CHECK(Has(d, "res=11:40000006+100,11:50000000+2000"));
}

static void TestNothingConfirmed() {
    Reset(0);
    uint32_t s;
    CHECK(rec.Record(MakeOp(1), 1, s));
    const std::string d = DumpText();
    CHECK(Has(d, "T1076_CONFIRMED none=1"));
    CHECK(Has(d, "role=window id=1:1 "));
}

static void TestNoOverwriteInFlight() {
    Reset(0);
    uint32_t s;
    for (uint32_t i = 1; i <= Capacity; ++i) CHECK(rec.Record(MakeOp(i), i, s));
    // Slot of op 1 is reused by op Capacity+1 but nothing is confirmed.
    CHECK(!rec.Record(MakeOp(99999), 1, s));
    CHECK(rec.dropped == 1);
    CHECK(rec.latest == Capacity);  // sequence not consumed
    Op op{};
    uint64_t ns = 0;
    CHECK(rec.Read(Capacity, op, ns) == Recorder::RowState::Ok && op.dim[0] == Capacity);
    CHECK(rec.Read(1, op, ns) == Recorder::RowState::Ok && op.dim[0] == 1);  // untouched
    // Confirming op 1 frees exactly its slot.
    marker.confirmed = 1;
    CHECK(rec.Record(MakeOp(Capacity + 1), 2, s));
    CHECK(s == Capacity + 1);
    CHECK(rec.Read(1, op, ns) == Recorder::RowState::Overwritten);
    CHECK(!rec.Record(MakeOp(Capacity + 2), 3, s));  // slot of op 2 still in flight
    CHECK(rec.dropped == 2);
}

static void TestRingWraparound() {
    Reset(0);
    uint32_t s;
    for (uint32_t i = 1; i <= Capacity * 3 + 17; ++i) {
        CHECK(rec.Record(MakeOp(i), i, s));
        CHECK(s == i);
        marker.confirmed = i - 1;  // GPU trails by one operation
    }
    CHECK(rec.dropped == 0);
    const uint32_t last = Capacity * 3 + 17;
    Op op{};
    uint64_t ns = 0;
    CHECK(rec.Read(last, op, ns) == Recorder::RowState::Ok && op.dim[0] == last);
    CHECK(rec.Read(last - Capacity, op, ns) == Recorder::RowState::Overwritten);
    const std::string d = DumpText();
    CHECK(Has(d, "in_flight=1"));
    CHECK(Has(d, "role=window id=1:12305 "));  // 3*4096+17
}

static void TestSequenceWrap() {
    const uint32_t first = 0xFFFFFFF0u;
    Reset(first);
    uint32_t s;
    uint32_t expect = first;
    for (int i = 0; i < 40; ++i) {
        CHECK(rec.Record(MakeOp(unsigned(i)), 1, s));
        ++expect;
        CHECK(s == expect);
        marker.confirmed = expect - 3;
    }
    CHECK(expect == 0x18u);  // wrapped through 0
    const std::string d = DumpText();
    CHECK(Has(d, "marker_valid=1"));
    CHECK(Has(d, "confirmed_out_of_range=0"));
    CHECK(Has(d, "in_flight=3"));
    CHECK(Has(d, "role=window id=1:23 "));
    CHECK(Has(d, "role=window id=1:24 "));
    // Sequence 0 is a legal operation id after the wrap.
    Op op{};
    uint64_t ns = 0;
    CHECK(rec.Read(0, op, ns) == Recorder::RowState::Ok);
}

static void TestIncompleteAndOverwrittenRead() {
    Reset(0);
    uint32_t s;
    for (uint32_t i = 1; i <= 5; ++i) CHECK(rec.Record(MakeOp(i), i, s));
    marker.confirmed = 2;
    rec.rows[4].stamp.store(0);  // writer is mid-update
    rec.rows[5].stamp.store((uint64_t(1) << 32) | (5 + Capacity));  // already reused
    const std::string d = DumpText();
    CHECK(Has(d, "role=window id=1:4 status=incomplete"));
    CHECK(Has(d, "role=window id=1:5 status=overwritten found_seq=4101"));
    CHECK(Has(d, "role=window id=1:3 status=ok"));
}

static void TestInvalidMarker() {
    Reset(0);
    uint32_t s;
    for (uint32_t i = 1; i <= 30; ++i) CHECK(rec.Record(MakeOp(i), i, s));
    marker.confirmed = 10;
    marker.gen = 77;  // stale / foreign marker memory
    std::string d = DumpText();
    CHECK(Has(d, "marker_valid=0"));
    CHECK(Has(d, "role=tail_unordered id=1:30 "));
    CHECK(!Has(d, "role=window"));
    marker.gen = rec.gen;
    marker.confirmed = 31;  // GPU claims more than the CPU recorded
    d = DumpText();
    CHECK(Has(d, "confirmed_out_of_range=1"));
    CHECK(!Has(d, "role=confirmed"));
    marker.confirmed = 10;
    marker.magic = 0;
    d = DumpText();
    CHECK(Has(d, "marker_valid=0"));
}

static void TestWindowTruncation() {
    Reset(0);
    Op copy{};
    copy.cs = T1125::Target;
    copy.kind = KindDispatch;
    copy.ud0 = 129;
    copy.offsets[0] = 0;
    copy.offsets[1] = 16;
    copy.offsets[2] = 32;
    uint32_t seq;
    CHECK(rec.Record(copy, 0, seq));
    CHECK(Has(DumpText(), "ud6=129 adjust=0,16,32"));
    Reset(0);
    uint32_t s;
    for (uint32_t i = 1; i <= 150; ++i) CHECK(rec.Record(MakeOp(i), i, s));
    marker.confirmed = 52;
    CHECK(Has(DumpText(), "role=window id=1:150 "));  // complete physical 98-row window
    marker.confirmed = 10;
    const std::string d = DumpText();
    CHECK(Has(d, "in_flight=140"));
    CHECK(Has(d, "T1076_WINDOW_TRUNCATED shown=128 in_flight=140"));
    CHECK(Has(d, "role=window id=1:138 "));
    CHECK(!Has(d, "role=window id=1:139 "));
}

static void TestDisarmed() {
    static Recorder fresh;
    std::string out;
    Dump(fresh, [&](const char* t, int n) { out.append(t, size_t(n)); });
    CHECK(Has(out, "T1076_STATE armed=0"));
}

static void TestDumpDoesNotAllocate() {
    Reset(0);
    uint32_t s;
    for (uint32_t i = 1; i <= 50; ++i) CHECK(rec.Record(MakeOp(i), i, s));
    marker.confirmed = 20;
    const struct mallinfo2 before = mallinfo2();
    const unsigned news = g_news;
    unsigned bytes = 0;
    Dump(rec, [&](const char*, int n) { bytes += unsigned(n); });  // no std::string growth in the sink
    const struct mallinfo2 after = mallinfo2();
    CHECK(bytes > 0);
    CHECK(g_news == news);
    CHECK(after.uordblks == before.uordblks && after.hblks == before.hblks);
}

// ---------------------------------------------------------------------------
// Concurrent reuse during extraction (T1089). One producer keeps recording at
// full speed so every slot is reused every Capacity operations; readers aim at
// the rows that are about to be rewritten. Every payload word is a function of
// the sequence number, so a snapshot mixed from two occupants cannot match. No
// snapshot may ever be accepted unless it equals MakeOp(seq) exactly. Under
// -fsanitize=thread any plain (non-atomic) payload access is also reported.
static std::atomic<bool> g_stop{false};

static void Producer(uint32_t lag) {
    uint32_t s;
    while (!g_stop.load(std::memory_order_relaxed)) {
        const uint32_t next = rec.latest.load(std::memory_order_relaxed) + 1;
        if (!rec.Record(MakeOp(next), uint64_t(next) * 7, s)) {
            std::this_thread::yield();  // cannot happen with the lags used below, but never spin forever
            continue;
        }
        // The "GPU" confirms everything except the newest `lag` operations.
        const uint32_t conf = s - lag;
        if (Dist(conf, rec.first) >= 0) __atomic_store_n(&marker.confirmed, conf, __ATOMIC_RELEASE);
    }
}

struct ReaderStats {
    std::atomic<uint64_t> ok{0}, contended{0}, mixed{0}, lines{0}, bad_lines{0};
};

static bool Deadline(std::chrono::steady_clock::time_point t0, double sec) {
    return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() > sec;
}

static void DirectReader(ReaderStats* st, unsigned salt) {
    const auto t0 = std::chrono::steady_clock::now();
    unsigned k = salt;
    while (!g_stop.load(std::memory_order_relaxed)) {
        const uint32_t l = rec.latest.load(std::memory_order_acquire);
        if (Dist(l, rec.first) < int32_t(Capacity)) continue;  // ring not yet wrapped once
        // The slot of seq is rewritten by seq + Capacity, i.e. within the next few records.
        const uint32_t seq = l - (Capacity - 1) + (k++ & 7);
        Op op;
        uint64_t ns = 0;
        const auto r = rec.Read(seq, op, ns);
        if (r == Recorder::RowState::Ok) {
            ++st->ok;
            const Op want = MakeOp(seq);
            if (ns != uint64_t(seq) * 7 || std::memcmp(&op, &want, sizeof op) != 0) ++st->mixed;
        } else {
            ++st->contended;
        }
        if (Deadline(t0, 12.0)) break;
    }
}

static void DumpReader(ReaderStats* st, unsigned) {
    const auto t0 = std::chrono::steady_clock::now();
    while (!g_stop.load(std::memory_order_relaxed)) {
        if (Dist(rec.latest.load(std::memory_order_acquire), rec.first) < int32_t(Capacity)) continue;
        Dump(rec, [&](const char* t, int) {
            if (std::strncmp(t, "T1076_ROW", 9) != 0) return;
            if (std::strstr(t, "status=incomplete") || std::strstr(t, "status=overwritten")) {
                ++st->contended;
                return;
            }
            ++st->lines;
            unsigned long long sub, q, gfx, cs, ns, h0, o0, r0, h1, o1, r1;
            unsigned gen, seq, draws, d0, d1, d2;
            char role[32], kind[32], res[256];
            const int n = std::sscanf(t,
                                      "T1076_ROW role=%31s id=%u:%u status=ok kind=%31s submit=%llu queue=%llx draws=%u "
                                      "dim=%u,%u,%u gfx=%llx cs=%llx ns=%llu res=%255s",
                                      role, &gen, &seq, kind, &sub, &q, &draws, &d0, &d1, &d2, &gfx, &cs, &ns, res);
            if (n != 14) {
                ++st->bad_lines;
                return;
            }
            const Op w = MakeOp(seq);
            bool good = gen == 1 && sub == w.submit && q == w.queue && draws == w.draws && d0 == w.dim[0] &&
                        d1 == w.dim[1] && d2 == w.dim[2] && gfx == w.gfx && cs == w.cs && ns == uint64_t(seq) * 7 &&
                        std::strcmp(kind, "dispatch") == 0;
            good = good && std::sscanf(res, "%llx:%llx+%llx,%llx:%llx+%llx", &h0, &o0, &r0, &h1, &o1, &r1) == 6 &&
                   h0 == w.res[0].handle && o0 == w.res[0].offset && r0 == w.res[0].range && h1 == w.res[1].handle &&
                   o1 == w.res[1].offset && r1 == w.res[1].range;
            if (!good) ++st->bad_lines;
        });
        ++st->ok;  // one completed extraction
        if (Deadline(t0, 12.0)) break;
    }
}

static void RunConcurrent(uint32_t lag, void (*reader)(ReaderStats*, unsigned), ReaderStats* out, unsigned nreaders,
                          uint64_t need_ok, uint64_t need_contended) {
    Reset(0);
    g_stop = false;
    std::vector<ReaderStats> st(nreaders);
    std::thread prod(Producer, lag);
    std::vector<std::thread> rd;
    for (unsigned i = 0; i < nreaders; ++i) rd.emplace_back(reader, &st[i], i * 3);
    const auto t0 = std::chrono::steady_clock::now();
    for (;;) {
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
        uint64_t a = 0, c = 0;
        for (auto& x : st) {
            a += x.ok.load(std::memory_order_relaxed);
            c += x.contended.load(std::memory_order_relaxed);
        }
        if ((a >= need_ok && c >= need_contended) || Deadline(t0, 12.0)) break;
    }
    g_stop = true;
    prod.join();
    for (auto& t : rd) t.join();
    for (auto& x : st) {
        out->ok += x.ok.load();
        out->contended += x.contended.load();
        out->mixed += x.mixed.load();
        out->lines += x.lines.load();
        out->bad_lines += x.bad_lines.load();
    }
    // The producer must really have reused every slot many times.
    CHECK(rec.recorded.load() > uint64_t(Capacity) * 8);
}

static void TestConcurrentReuseDirectRead() {
    ReaderStats s;
    // lag 1: everything but the newest op is confirmed, so every slot is reusable at full speed.
    RunConcurrent(1, DirectReader, &s, 2, 200000, 2000);
    std::fprintf(stderr, "  direct: ok=%llu contended=%llu mixed=%llu recorded=%llu\n", (unsigned long long)s.ok.load(),
                 (unsigned long long)s.contended.load(), (unsigned long long)s.mixed.load(), (unsigned long long)rec.recorded.load());
    CHECK(s.mixed == 0);
    CHECK(s.ok >= 200000);
    CHECK(s.contended >= 2000);  // proves reuse really overlapped the extraction
}

static void TestConcurrentReuseDuringDump() {
    ReaderStats s;
    // The GPU lags by Capacity-30 operations, so the confirmed row and the whole
    // suspect window sit in the slots the producer rewrites ~30 records later.
    RunConcurrent(Capacity - 30, DumpReader, &s, 2, 3000, 100);
    std::fprintf(stderr, "  dump: extractions=%llu rows_ok=%llu contended=%llu bad_rows=%llu\n", (unsigned long long)s.ok.load(),
                 (unsigned long long)s.lines.load(), (unsigned long long)s.contended.load(), (unsigned long long)s.bad_lines.load());
    CHECK(s.bad_lines == 0);
    CHECK(s.lines > 0);
    CHECK(s.contended >= 100);
}

int main() {
    TestCorrespondence();
    TestNothingConfirmed();
    TestNoOverwriteInFlight();
    TestRingWraparound();
    TestSequenceWrap();
    TestIncompleteAndOverwrittenRead();
    TestInvalidMarker();
    TestWindowTruncation();
    TestDisarmed();
    TestDumpDoesNotAllocate();
    TestConcurrentReuseDirectRead();
    TestConcurrentReuseDuringDump();
    if (g_fail) {
        std::fprintf(stderr, "T1076 ring test: %d failure(s)\n", g_fail);
        return 1;
    }
    std::puts("T1076 ring test PASS (12 cases)");
    return 0;
}
