// SPDX-License-Identifier: GPL-3.0-or-later
// Reuses selected renderer Snapshots and T3312 observation adapter.
#include "t8_frame_profile.h"
#include "t3312_settings.h"
#include <cassert>
int main(){
 T8::Profile::Snapshots s;
 for(unsigned cut=0;cut<4;cut++){
  if(cut){LiftVcProfile p{};p.frames=1;assert(s.PublishOutcome(p,1,cut+1,1,1,cut+1,false,true,cut+1));}
  else {LiftVcProfile p{};assert(s.PublishOutcome(p,1,1,1,1,1,false,true,1));}
  // Read actual coherent output; test cut labels are external fixture inputs.
  LiftVcPresentationSnapshot p{};assert(s.ReadPresentation(p));
  printf("{\"cut\":%u,\"time_ns\":%u,\"valid\":%u,\"generation\":%llu,\"sequence\":%llu,\"completed\":%llu,\"images\":%llu,\"blanks\":%llu,\"failed\":%llu,\"host_sequence\":%llu}\n",cut,1000000000+(cut+1)*1000,unsigned(p.state==1||p.state==2),(unsigned long long)p.generation,(unsigned long long)p.last_sequence,(unsigned long long)p.completed,(unsigned long long)p.images,(unsigned long long)p.blanks,(unsigned long long)p.failed,(unsigned long long)p.host_sequence);
 }
 LiftRendererSettings r{};r.size=sizeof(r);r.version=1;
 T3312::Read(&r,5000,[](auto*d){*d={};d->revision=1;return 1;},[](auto*){return 0;},[]{return T3312::Observed{1280,720,3,1280,720,4000,4000};});
 assert(r.flags&LRS_PASS_VALID);fprintf(stderr,"{\"origin\":%u,\"width\":%u,\"height\":%u,\"flags\":%u,\"runtime_valid\":%u}\n",r.pass_origin,r.pass_width,r.pass_height,r.flags,r.runtime.valid);
}
