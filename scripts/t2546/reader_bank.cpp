#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <map>
#include <set>
#include <stdexcept>
#include <vector>
#include <iostream>
#include "renderer/replay/frame_v2_reader.h"
int main(int argc,char **argv){try{std::ifstream in(argv[1],std::ios::binary|std::ios::ate);size_t n=in.tellg();FrameV2Index index;index.load([&](size_t o,size_t s){if(o>n||s>n-o)throw std::runtime_error("truncated");std::vector<uint8_t>b(s);in.seekg(o);if(!in.read((char*)b.data(),s))throw std::runtime_error("read");return b;},n,true);std::cout<<"WIRE_OK blobs="<<index.blobs.size()<<" events="<<index.events.size()<<"\n";}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
