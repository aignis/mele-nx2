#include "t1125_dispatch.h"
#include <cassert>
#include <vector>

int main() {
    using namespace T1125;
    unsigned calls = 0;
    Dispatch(false, [] { assert(false); }, [&] { ++calls; });
    assert(calls == 1 && progress.load() == 0);
    for (unsigned stop = 0; stop <= 3; ++stop) {
        std::vector<Phase> phases;
        auto visit = [&](Phase expected) {
            const auto current = progress.load();
            assert((current >> 2) == stop + 1);
            assert((current & 3) == expected);
            phases.push_back(expected);
            if (stop && phases.size() == stop) throw stop;
        };
        try {
            Dispatch(true, [&] { visit(phases.empty() ? DrainPrevious : DrainTarget); },
                     [&] { visit(RecordTarget); });
            assert(stop == 0 && phases.size() == 3 && (progress.load() & 3) == Idle);
        } catch (unsigned failed) {
            assert(failed == stop && (progress.load() & 3) == phases.back());
        }
    }
}
