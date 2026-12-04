#include "t3018_profile.h"
#include "t2736_hooks.h"
#include <cassert>
#include <cstring>
#include <cstdio>
extern "C" const char* lift_r0v3_status_text();
extern "C" void lift_r0v3_ack_status();
extern "C" int r0v3_begin(const char*,uint64_t,uint64_t);
int main(int argc,char** argv){
 lift_r0v3_arm();assert(strstr(lift_r0v3_status_text(),"OFF"));
 assert(r0v3_begin(nullptr,1,1024)==-1);assert(strstr(lift_r0v3_status_text(),"ERROR"));lift_r0v3_ack_status();assert(!*lift_r0v3_status_text());
 r0p_configure(6);assert(!r0v3_begin(argv[1],1,65536));assert(strstr(lift_r0v3_status_text(),"ACTIVO"));lift_r0v3_ack_status();assert(strstr(lift_r0v3_status_text(),"ACTIVO"));
 for(int i=0;i<3;i++){R0V3Event e{};e.kind=RV_FRAME;lift_r0v3_event(&e,nullptr,0);}assert(strstr(lift_r0v3_status_text(),"CERRANDO"));lift_r0v3_stop();assert(strstr(lift_r0v3_status_text(),"TOTALES detenidos"));lift_r0v3_ack_status();assert(!*lift_r0v3_status_text());puts("PASS OFF/start failure/active acknowledgment/three frames/stop/ack");
}
