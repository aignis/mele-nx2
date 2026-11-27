#!/usr/bin/env python3
"""Exercise the existing missing-build-id read/write gate, without a fake session."""
import argparse,subprocess,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('overlay',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
source=a.output/'cache-policy.cpp'
source.write_text(r'''#include "t8_cache_io.h"
#include <cassert>
int main(int argc,char**argv){
 assert(argc==2);std::filesystem::path root=argv[1];std::filesystem::create_directory(root);
 assert(!T8::Cache::HasBuild());
 const unsigned char bytes[]={1,2,3};
 assert(!T8::Cache::Write(root/"forbidden.bin",bytes,sizeof bytes));
 std::vector<unsigned char> data={9};assert(!T8::Cache::Read(root/"forbidden.bin",data));assert(data.empty());
 assert(T8::Cache::SelectProfile(root,bytes,sizeof bytes).empty());
 assert(std::filesystem::is_empty(root));
}
''')
cmd=['c++','-std=c++20','-O2','-I'+str(a.overlay),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash',str(source),'-o',str(a.output/'cache-policy')]
with (a.output/'build.log').open('w') as log:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
subprocess.run([str(a.output/'cache-policy'),str(a.output/'empty-cache')],check=True)
(a.output/'result.json').write_text(json.dumps({'missing_build_id':True,'read_blocked':True,'write_blocked':True,'profile_cache_blocked':True,'cache_stays_empty':True}))
print('PASS existing cache identity gate blocks reads, writes and persisted profiles')
