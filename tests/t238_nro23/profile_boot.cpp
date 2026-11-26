#include "t238_profile_capture.h"
#include "t235_shader_package.h"
#include <cassert>
int main(int argc,char**argv) {
 if(argc!=4)return 2;
 if(!lift_session_reserve(argv[1],argv[2],1,2))return 3;
 std::ifstream input(argv[3],std::ios::binary);
 std::vector<unsigned char> file((std::istreambuf_iterator<char>(input)),{});
 if(file.size()!=sizeof(T8::Cache::Header)+sizeof(Shader::Profile))return 4;
 const void* p=file.data()+sizeof(T8::Cache::Header);
 if(!T238::Capture(p,sizeof(Shader::Profile)))return 5;
 auto root=std::filesystem::path(lift_session_directory());
 std::ifstream raw(root/"f952-profile.raw",std::ios::binary);
 std::vector<unsigned char> bytes((std::istreambuf_iterator<char>(raw)),{});
 if(bytes.size()!=sizeof(Shader::Profile)||std::memcmp(bytes.data(),p,bytes.size()))return 6;
 // A second capture must preserve the first bytes and metadata.
 if(T238::Capture(p,sizeof(Shader::Profile)))return 7;
 auto pkg=root/"package";std::filesystem::create_directory(pkg);
 std::filesystem::copy_file(root/"f952-profile.bin",pkg/"profile.bin");
 std::ifstream blob(pkg/"profile.bin",std::ios::binary);
 std::vector<unsigned char> b((std::istreambuf_iterator<char>(blob)),{});
 auto hash=XXH3_128bits(b.data(),b.size());char digest[33];
 std::snprintf(digest,sizeof digest,"%016llx%016llx",(unsigned long long)hash.high64,(unsigned long long)hash.low64);
 std::ofstream index(pkg/"native.tsv");
 index<<"ME1_F952_NATIVE_V1\n"<<T8_CACHE_ID<<"\nprofile.bin "<<b.size()<<" "<<digest<<"\n";index.close();
 setenv("ME1_T8_SHADER_PACKAGE",pkg.string().c_str(),1);
 T235::Open(p,bytes.size());if(T235::package.empty())return 8;
 bytes[0]^=1;T235::Open(bytes.data(),bytes.size());if(!T235::package.empty())return 9;
 lift_session_end();return 0;
}
