// Host-only fatal assertions and empty guest-thread context for the offline compiler.
#include <cstdio>
#include <cstdlib>
namespace Libraries::Kernel { struct Pthread; thread_local Pthread* g_curthread=nullptr; }
void assert_fail_impl(){std::fprintf(stderr,"T985 compiler assertion failed\n");std::abort();}
[[noreturn]] void unreachable_impl(){std::fprintf(stderr,"T985 compiler unreachable\n");std::abort();}
void assert_fail_debug_msg(const char* text){std::fprintf(stderr,"T985 compiler assertion: %s\n",text);std::abort();}
