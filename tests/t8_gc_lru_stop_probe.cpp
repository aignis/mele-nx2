// Compile/run the actual f952 LRU header, without replacing its traversal.
#include <cstdio>
#include <type_traits>
#include "common/lru_cache.h"
int main() {
    Common::LeastRecentlyUsedCache<unsigned, unsigned long long> cache;
    for (unsigned i=0;i<585;i++) cache.Insert(i,0);
    unsigned calls=0, stop_returns=0;
    auto visit=[&](unsigned) -> bool {++calls;if(calls>512){++stop_returns;return true;}return false;};
    cache.ForEachItemBelow(0,visit);
    std::printf("callbacks=%u stop_returns=%u expected_callbacks=513 actual_trait=%u corrected_trait=%u\n",
        calls,stop_returns,
        std::is_same_v<std::invoke_result<decltype(visit),unsigned>,bool>,
        std::is_same_v<std::invoke_result_t<decltype(visit),unsigned>,bool>);
    return calls==513 ? 0 : 1;
}
