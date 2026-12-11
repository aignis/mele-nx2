#include "t3059_present.h"
#include <cassert>
extern "C" int lift_capture_io_close(FILE*f){return fclose(f);}
extern "C" int lift_capture_io_close_untracked(FILE*f){return fclose(f);}
extern "C" void lift_capture_io_report(const char*,int){}
static uint64_t now(){static uint64_t t;return ++t;}
int main(int argc,char **argv){assert(argc==2);T3059::Start(argv[1]);T3059::Mark();auto f=T3059::Begin(now);assert(f.WaitTicket(1,[]{return true;}));f.stage=5;T3059::End(f,0);T3059::Stop();}
