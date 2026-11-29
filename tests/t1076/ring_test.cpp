// T1076 host regression for the breadcrumb ring (pure logic).
// Build: g++ -std=c++17 -O1 -Wall -I<dir with t1076_breadcrumbs.h> ring_test.cpp -o ring_test
#include "t1076_breadcrumbs.h"

#include <cstdlib>
#include <malloc.h>
#include <new>
#include <string>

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
    uint32_t s;
    for (uint32_t i = 1; i <= 100; ++i) CHECK(rec.Record(MakeOp(i), i, s));
    marker.confirmed = 10;
    const std::string d = DumpText();
    CHECK(Has(d, "in_flight=90"));
    CHECK(Has(d, "T1076_WINDOW_TRUNCATED shown=24 in_flight=90"));
    CHECK(Has(d, "role=window id=1:34 "));
    CHECK(!Has(d, "role=window id=1:35 "));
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
    if (g_fail) {
        std::fprintf(stderr, "T1076 ring test: %d failure(s)\n", g_fail);
        return 1;
    }
    std::puts("T1076 ring test PASS (10 cases)");
    return 0;
}
