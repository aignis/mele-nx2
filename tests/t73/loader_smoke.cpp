#include "t235_shader_package.h"
#include <cassert>
extern "C" const char* lift_session_build(){return "t73-loader-negative-tests";}
int main(){unsigned char profile[16]{};T235::Open(profile,sizeof(profile));assert(T235::package.empty());assert(T235::files.empty());}
