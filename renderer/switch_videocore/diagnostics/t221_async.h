// SPDX-License-Identifier: MIT
#pragma once
#include <memory>
#include <utility>
#include "lift_gc_guard.h"
namespace T221 {
struct AsyncPin { AsyncPin(){lift_gc_async_begin();} ~AsyncPin(){lift_gc_async_end();} };
template<class Scheduler,class F> void DeferPriority(Scheduler& scheduler,F&& fn) {
 auto pin=std::make_shared<AsyncPin>();
 scheduler.DeferPriorityOperation([pin=std::move(pin),fn=std::forward<F>(fn)]() mutable {fn();});
}
}
