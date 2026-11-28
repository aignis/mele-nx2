// Exercise the current Switch-selected cache header using host execution only.
#include "t8_cache_io.h"
#include "shader_recompiler/profile.h"
#include <cassert>
#include <iostream>
extern "C" const char* lift_session_build() {
    // Known control build, not an attribution of downloaded files to this build.
    return "6eccb2c6d856b4b0a34625982c777acc";
}
int main(int argc, char** argv) {
    static_assert(sizeof(T8::Cache::Header) == 88);
    static_assert(sizeof(Shader::Profile) == 60);
    assert(argc >= 3);
    const std::filesystem::path out(argv[1]);
    assert(!std::filesystem::exists(out));
    std::filesystem::create_directories(out);
    std::vector<unsigned char> synthetic(60, 0), decoded;
    assert(T8::Cache::Write(out/"synthetic-control.bin",synthetic.data(),synthetic.size()));
    assert(T8::Cache::Read(out/"synthetic-control.bin",decoded) && decoded==synthetic);
    for(int i=2;i<argc;++i) {
        auto status=T8::Cache::ReadDetailed(argv[i],decoded);
        assert(status!=T8::Cache::ReadStatus::Hit && decoded.empty());
        std::cout<<argv[i]<<" "<<T8::Cache::StatusName(status)<<std::endl;
    }
}
