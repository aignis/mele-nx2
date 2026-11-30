#include <cstdlib>
void assert_fail_impl() {std::abort();}
[[noreturn]] void unreachable_impl() {std::abort();}
extern "C" [[noreturn]] void __assert_func(const char*,int,const char*,const char*) {std::abort();}
