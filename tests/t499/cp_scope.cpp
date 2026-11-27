#include "t8_frame_profile.h"
#include <cassert>
#include <thread>
int main(){for(auto* counter:{&T8::Profile::cp_upload_ns,&T8::Profile::cp_detile_ns,&T8::Profile::cp_stencil_ns}) {
 auto before=counter->load(); {T8::Profile::CpScope scope{*counter};std::this_thread::sleep_for(std::chrono::microseconds(10));}assert(counter->load()>before);
}}
