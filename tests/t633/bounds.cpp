#include "t633_resolution_measure.h"
#include <cassert>
static unsigned mode;
extern "C" unsigned lift_overlay_resolution_mode(){return mode;}
int main(){
 using namespace T633;
 collector={};assert(Begin());auto& s=collector.pending;s.width=1920;s.height=1080;
 s.attachments[0].vk_w=1920;s.attachments[0].vk_h=1080;
 Viewport(0,0,0,1280,720,0,0,1920,1080);Commit();
 assert(collector.samples[0].viewport[0].effective_w==1280);
 assert(collector.samples[0].viewport[0].effective_h==720);
 assert(Begin());collector.pending=collector.samples[0];Commit();assert(collector.count==1);
 assert(Begin());collector.pending.width=1920;collector.pending.height=1080;
 Viewport(0,0,720,1280,-720,100,50,500,300);Commit();
 assert(collector.samples[1].viewport[0].effective_w==500);
 assert(collector.samples[1].viewport[0].effective_h==300);
 for(unsigned i=0;i<40;++i)if(Begin()){collector.pending.width=i+1;Commit();}
 assert(collector.count==16);assert(collector.dropped>0);
 FILE* f=std::tmpfile();assert(f);Flush(f);assert(collector.count==0);assert(collector.next>T8::Profile::Now());std::fclose(f);
 assert(!Begin());
 for(unsigned boot : {0u,1u,0u}){mode=boot;collector={};assert(Begin());collector.pending.width=1920;collector.pending.height=1080;Viewport(0,0,0,boot?1280:1920,boot?720:1080,0,0,1920,1080);Commit();assert(collector.samples[0].mode==boot);assert(collector.samples[0].viewport[0].effective_h==(boot?720:1080));}
 std::puts("PASS allocation1080/render720, negative viewport, scissor, dedup, bounded16, frame flush and cooldown");
}
