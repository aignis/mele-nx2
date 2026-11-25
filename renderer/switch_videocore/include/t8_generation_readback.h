/* SPDX-License-Identifier: MIT */
#pragma once
#include "t8_generation_download.h"
#include <memory>
namespace T8 {
/* Construct before mapping/recording a download, inside an acknowledged job.
 * Shared ownership survives a deferred callback and pins resume until Retire. */
class GenerationReadback {
 uint64_t generation{};
 std::shared_ptr<GenerationPendingCopy> pending;
public:
 GenerationReadback(){LiftPauseReport state;lift_pause_snapshot(&state);if(!state.all_acked)throw std::runtime_error("download before generation acknowledgement");generation=state.generation;pending=std::make_shared<GenerationPendingCopy>(generation);}
 template<class F>void Copy(F&& body)const{
  try{{GenerationCopyGuard guard(generation);body();}pending->Retire();}
  catch(...){pending->Retire();throw;}
 }
};
}
