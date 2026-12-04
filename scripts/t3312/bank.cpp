// SPDX-License-Identifier: MIT
#include "t3312_settings.h"
#include "t8_diag_switches.h"
#include <cassert>
#include <thread>
#include <atomic>
#include <cstdio>
int main(){
 t8_diag_reset();LiftRendererDiagSettings d{};assert(t8_diag_settings_snapshot(&d));assert(d.known_mask==63&&d.effective_mask==31&&d.option[T8_DIAG_HASH]==T8_HASH_TRACKED);
 auto rev=d.revision;assert(t8_diag_set(99,0)==-1);assert(t8_diag_set(T8_DIAG_HASH,99)==-1);t8_diag_settings_snapshot(&d);assert(d.revision==rev);
 assert(!t8_diag_set(T8_DIAG_HASH,T8_HASH_OFF));t8_diag_settings_snapshot(&d);assert(d.revision>rev);
 LiftRendererRuntimeSettings runtime{};runtime.size=sizeof runtime;runtime.version=1;runtime.revision=1;runtime.valid=LRS_RESOLUTION|LRS_REQUEST_TIME|LRS_FPS_REQUEST;runtime.requested_height=720;runtime.boot_height=0;runtime.request_ns=100;
 runtime.fps_requested=30; // selected != confirmed pacing; FPS_EFFECTIVE remains clear.
 T3312::Observed obs{1920,1080,3,1920,1080,90,90};LiftRendererSettings s{};
 auto read=[&](auto provider){s={};s.size=sizeof s;s.version=1;return T3312::Read(&s,200,t8_diag_settings_snapshot,provider,[&]{return obs;});};
 auto stable=[&](auto*p){*p=runtime;return 1;};assert(read(stable));assert((s.flags&LRS_COHERENT)&&s.dimension_state==LRS_PENDING&&s.runtime.requested_height==720&&s.pass_height==1080);assert(!(s.runtime.valid&LRS_FPS_EFFECTIVE));
 obs.pass_ns=150;assert(read(stable)&&s.dimension_state==LRS_OBSERVED_OTHER);
 obs.pass_height=720;assert(read(stable)&&s.dimension_state==LRS_OBSERVED_MATCH&&s.pass_origin==3);
 unsigned calls=0;assert(read([&](auto*p){*p=runtime;p->revision=++calls;return 1;}));assert((s.flags&LRS_CHANGED)&&!(s.flags&LRS_COHERENT)&&s.dimension_state==LRS_UNKNOWN);
 calls=0;assert(read([&](auto*p){*p=runtime;if(++calls==2)t8_diag_set(T8_DIAG_EOP,1);return 1;}));assert(s.flags&LRS_CHANGED);
 obs={};assert(read([](auto*){return 0;}));assert((s.flags&LRS_COHERENT)&&!(s.flags&(LRS_RUNTIME_AVAILABLE|LRS_PASS_VALID|LRS_OUTPUT_VALID))&&s.dimension_state==LRS_UNKNOWN&&s.runtime.valid==0);
 obs={1,1,3,1,1,1,1};s={};s.size=sizeof s;s.version=1;T3312::Read(&s,16000000000ull,t8_diag_settings_snapshot,stable,[&]{return obs;});assert(!(s.flags&(LRS_PASS_VALID|LRS_OUTPUT_VALID)));
 // Concurrent actual setter/snapshot: coherent revision and invalid values never publish.
 std::atomic<bool> stop=false;std::thread writer([&]{while(!stop){t8_diag_set(T8_DIAG_HASH,T8_HASH_FULL);t8_diag_set(T8_DIAG_HASH,T8_HASH_TRACKED);}});
 for(unsigned i=0;i<10000;i++){t8_diag_settings_snapshot(&d);assert(d.revision&&d.option[T8_DIAG_HASH]<5&&d.effective_mask==31);}stop=true;writer.join();
 s={};s.size=1;s.version=1;assert(!T3312::Read(&s,0,t8_diag_settings_snapshot,stable,[&]{return obs;}));
 puts("PASS pending request, observed mismatch/match, changed runtime/diag revisions, missing/stale data, requested FPS != effective, invalid setters, 10000 concurrent coherent diag snapshots");
}
