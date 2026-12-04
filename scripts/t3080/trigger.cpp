#include "t3077_admission.h"
#include <cassert>
#include <filesystem>
#include <cstdio>
#include <fstream>
extern "C" const char* lift_r0v3_status_text();
extern "C" void lift_r0v3_ack_status();
int main(){
 std::filesystem::create_directories("sdmc:/switch");
 std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"1\n";
 std::ofstream("sdmc:/switch/me1-r0v3.scene")<<R"({"scene":"Normandy-local-fixture","save":"fixture","camera":"fixed","build":"T3080","witness_sha256":"1111111111111111111111111111111111111111111111111111111111111111"})";
 lift_r0v3_arm();assert(!lift_r0v3_enabled());
 for(unsigned i=0;i<7;i++){T3077::Frame();T2736::Emit(RV_FRAME);}
 assert(T3077::frame==8);lift_r0v3_ack_status();assert(!lift_r0v3_enabled());lift_r0v3_poll_capture();assert(lift_r0v3_enabled());
 uint32_t words[]={0xc0021000,0x68750001,0x31303041,0};LiftVcSpan d{0x500000,words,4};
 {T3077::Record r(&d,1,nullptr,0);r.Publish(101);}
 lift_r0v3_request_capture();lift_r0v3_poll_capture();assert(lift_r0v3_enabled()); // active capture cannot restart
 {T3077::Record r(&d,1,nullptr,0);r.Publish(102);}
 for(unsigned i=0;i<3;i++){T3077::Frame();T2736::Emit(RV_FRAME);}
 lift_r0v3_stop();puts(lift_r0v3_status_text());puts("PASS explicit post-seven-frame capture; real config/scene load; duplicate request does not reset session");
}
