#include "t3059_present.h"
#include <cassert>
#include <cstring>
static int reports;
extern "C" int lift_capture_io_close(FILE*f){return fclose(f);}
extern "C" int lift_capture_io_close_untracked(FILE*f){return fclose(f);}
extern "C" void lift_capture_io_report(const char*s,int){assert(!strcmp(s,"overlap_trace_loss"));++reports;}
int main(int argc,char **argv){assert(argc==2);T3059::Start(argv[1]);T3059::Mark();assert(strstr(T3059::status,"OVERLAP"));for(int i=0;i<100;i++){lift_overlap_admit(1);lift_overlap_return(0);}T3059::Stop();assert(reports==1);assert(strstr(T3059::status,"FAILED"));}
