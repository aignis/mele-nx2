// SPDX-License-Identifier: GPL-3.0-or-later
#include "emitted_step.h"
#include <assert.h>
#include <string.h>
using namespace lift_cpp;
static uint64_t offered;
static uint64_t terminal(GuestContext *,uint64_t q){offered=q;return 0;}
static uint64_t early(GuestContext *c,uint64_t q){offered=q;c->rip=0x1234;return 3;}
static uint64_t overcount(GuestContext *,uint64_t q){return q+1;}
static void single(GuestContext *c){++c->rip;}
int main(int argc,char **argv){
 GuestContext c{},other{};c.rip=0x80;
 Executor e{c,nullptr,nullptr,nullptr,nullptr};e.quota=8;
 if(argc>1){
  if(!strcmp(argv[1],"overcount"))dispatch_emitted(e,c,overcount);
  else if(!strcmp(argv[1],"zero")){e.quota=0;dispatch_emitted(e,c,terminal);}
  else if(!strcmp(argv[1],"foreign"))dispatch_emitted(e,other,terminal);
  else if(!strcmp(argv[1],"null"))dispatch_emitted(e,c,static_cast<uint64_t(*)(GuestContext*,uint64_t)>(nullptr));
  return 2;
 }
 dispatch_emitted(e,c,terminal);assert(offered==8&&e.quota==8&&c.rip==0x80);
 dispatch_emitted(e,c,early);assert(offered==8&&e.quota==5&&c.rip==0x1234);
 // The old one-instruction API retains its accounting.
 dispatch_emitted(e,c,single);assert(e.quota==4&&c.rip==0x1235);
 e.hle_depth=2;e.quota=0;e.skipped_hle=7;
 dispatch_emitted(e,c,early);assert(offered==uint64_t(~0u)-7&&e.quota==0&&e.skipped_hle==10);
 dispatch_emitted(e,c,terminal);assert(e.quota==0&&e.skipped_hle==10);
 dispatch_emitted(e,c,single);assert(e.quota==0&&e.skipped_hle==11);
 puts("PASS terminal early-return single-instruction nested-HLE");
}
