#include <cstdlib>
void assert_fail_impl() {std::abort();}
[[noreturn]] void unreachable_impl() {std::abort();}
extern "C" [[noreturn]] void __assert_func(const char*,int,const char*,const char*) {std::abort();}

#include <cstdio>
#include <fcntl.h>
#include <unistd.h>
#include <cstring>
extern "C" {
#include "lift_abort_context.h"
void lift_crash_report_abort(const LiftAbortContext* c) {
 char path[2048];snprintf(path,sizeof path,"%s.runtime",getenv("CHAIN_TEST_PATH"));
 int fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0600);write(fd,c,sizeof(*c));fsync(fd);close(fd);
}
int lift_session_failure(const char*,const char*,int64_t,uint64_t,int,uint32_t) {return 0;}
}
