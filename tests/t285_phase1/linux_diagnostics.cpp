// SPDX-License-Identifier: GPL-2.0-or-later
// Real Linux platform provider; session implementation is compiled separately.
#include "linux_diagnostics.h"
#include "lift_session.h"
#include <chrono>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <sys/random.h>
#include <sys/stat.h>
#include <unistd.h>
extern "C" uint64_t t590_clock_tick(void) {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
extern "C" uint64_t t590_clock_frequency(void) { return 1000000000ull; }
__attribute__((constructor)) static void t590_session_initialize() {
 uint64_t entropy[2]{};
 size_t used=0;while(used<sizeof entropy){ssize_t n=getrandom(reinterpret_cast<char*>(entropy)+used,sizeof entropy-used,0);if(n<0&&errno==EINTR)continue;if(n<=0){std::perror("T590 getrandom");std::_Exit(120);}used+=size_t(n);}
 if(mkdir("diagnostics",0700)!=0 && errno!=EEXIST){std::perror("T590 diagnostics mkdir");std::_Exit(121);}
 if(!lift_session_reserve("diagnostics",T590_DIAGNOSTIC_BUILD,entropy[0],entropy[1])){std::fprintf(stderr,"T590 session reservation failed errno=%d\n",errno);std::_Exit(122);}
 std::fprintf(stderr,"T590_DIAGNOSTICS directory=%s cache_identity=absent clock=steady_ns\n",lift_session_directory());
}
