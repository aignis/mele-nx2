// SPDX-License-Identifier: GPL-2.0-or-later
#include "workflow.h"
#include <cassert>
#include <fstream>
#include <string>
#include <vector>
using namespace Selfcheck132;
struct Fake:Backend {
 std::string file,marker;int reject=-1,probe=0;unsigned steps=0;bool shown=false,clean=false;
 std::string Read(){std::ifstream in(file);return {std::istreambuf_iterator<char>(in),{}};}
 Outcome Marker() override {assert(Read().find("START\nBEFORE marker\n")==0);return ReadMarker(marker.c_str());}
 Outcome Step(unsigned i) override {assert(Read().find(std::string("BEFORE ")+Stages[i]+"\n")!=std::string::npos);++steps;if(int(i)==reject)return {i<8?int(i)+10:2,"injected early failure"};return i==9?Outcome{probe,probe?"measurement failed":"measurement complete"}:Outcome{0,"ok"};}
 void Cleanup(Journal&) override {clean=true;}
 void Show(Outcome r,const char*) override {shown=true;assert(clean||steps==0);if(r.code!=2)assert(Read().find("FINAL code=")!=std::string::npos);}
};
int FailSync(int){errno=EIO;return -1;}
int main(int argc,char** argv){assert(argc==2);std::string dir=argv[1];unsigned cases=0;
 for(const std::string& bytes:{std::string(),std::string("0\n"),std::string("1"),std::string("1\r\n"),std::string("1\nX"),std::string("1\n")}){
  Fake b;b.file=dir+"/marker-case-"+std::to_string(cases++);b.marker=dir+"/marker";{std::ofstream f(b.marker);f<<bytes;}
  Journal j(b.file.c_str());Outcome r=Execute(j,b,b.file.c_str());assert(b.shown);assert(r.code==0);assert(b.steps==(bytes=="1\n"?10u:0u));
 }
 for(int reject=-1;reject<10;++reject){Fake b;b.file=dir+"/stage-"+std::to_string(cases++);b.marker=dir+"/marker";b.reject=reject;Journal j(b.file.c_str());Outcome r=Execute(j,b,b.file.c_str());assert(b.shown&&b.clean);assert(b.steps==(reject<0?10u:unsigned(reject+1)));assert(r.code==(reject<0?0:reject<8?reject+10:2));}
 for(int code:{1,2}){Fake b;b.file=dir+"/probe-"+std::to_string(cases++);b.marker=dir+"/marker";b.probe=code;Journal j(b.file.c_str());assert(Execute(j,b,b.file.c_str()).code==code);assert(b.shown);}
 {Fake b;b.file=dir+"/missing";b.marker=dir+"/absent";Journal j(b.file.c_str());assert(Execute(j,b,b.file.c_str()).code==0&&b.steps==0&&b.shown);++cases;}
 {Fake b;b.file=dir+"/no-parent/log";Journal j(b.file.c_str());assert(Execute(j,b,b.file.c_str()).code==2&&b.steps==0&&b.shown);++cases;}
 {Fake b;b.file=dir+"/sync-failure";Journal j(b.file.c_str(),FailSync);assert(Execute(j,b,b.file.c_str()).code==2&&b.steps==0&&b.shown);++cases;}
 {Fake b;b.file=dir+"/dev-full-unused";Journal j(b.file.c_str());close(j.fd);j.fd=open("/dev/full",O_WRONLY);assert(Execute(j,b,b.file.c_str()).code==2&&b.steps==0&&b.shown);++cases;}
 printf("PASS %u functional cases: START ordering, exact marker, all early stages, probe failure, journal open/write/fsync failure, mandatory display callback\n",cases);
}
