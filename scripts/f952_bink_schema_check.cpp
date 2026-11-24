#include "f952_abi_adapter.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
int main(int argc,char**argv) try {
 if(argc!=3) throw std::runtime_error("usage: schema_check metadata spv");
 std::ifstream meta(argv[1]);std::string text((std::istreambuf_iterator<char>(meta)),{});if(!meta.eof()&&meta.fail())throw std::runtime_error("metadata read");
 auto m=f952::parse_f952_metadata(text);
 std::ifstream in(argv[2],std::ios::binary|std::ios::ate);auto n=in.tellg();if(n<0||n%4)throw std::runtime_error("bad spv length");std::vector<uint32_t>w(size_t(n)/4);in.seekg(0);if(!in.read(reinterpret_cast<char*>(w.data()),n))throw std::runtime_error("spv read");
 auto x=f952::inspect_spirv_module(w);std::set<uint32_t> a,b;for(const auto& item:m.bindings)a.insert(item.spirv_binding);for(const auto& item:x.set0_bindings)b.insert(item.first);if(a!=b)throw std::runtime_error("SPIR-V bindings differ");
 for(const auto& spec:m.bindings) if(spec.kind==f952::ResourceKind::SampledImage || spec.kind==f952::ResourceKind::StorageImage) {
    const auto& image=x.set0_bindings.at(spec.spirv_binding).image;
    if(!image) throw std::runtime_error("image type absent in SPIR-V");
    (void)f952::verify_spirv_image_view(*image,spec.kind,spec.format,spec.prefer_native_view);
 }

 std::cout<<"ADAPTER_PARSE_REFLECTION_PASS bindings="<<a.size()<<" ud_mask="<<m.ud_mask<<"\n";return 0;
}catch(const std::exception&e){std::cerr<<"ADAPTER_FAIL "<<e.what()<<"\n";return 1;}
