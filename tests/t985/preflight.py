#!/usr/bin/env python3
"""Validate supplied native83 inputs. This does not certify a complete package."""
from pathlib import Path
import argparse, hashlib, json, shutil, struct, subprocess
BUILD = "bf9c18d44d1ea0764d7712ab34a10a88"
IDENTITY = "1c7896dad0b65d697d19e4425eb9b9d0d0e517f1dbcdc98a417da93fc88223d5"
ROOT = Path(__file__).resolve().parents[2]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--profile", type=Path, required=True)
 p.add_argument("--target-tree", type=Path, required=True)
 p.add_argument("--out", type=Path, required=True)
 a=p.parse_args(); b=a.profile.read_bytes()
 component="phase0-v1-"+BUILD.encode().hex(); h=14695981039346656037
 for c in component.encode(): h=((h^c)*1099511628211)&((1<<64)-1)
 assert len(b)==148 and b[:65]==IDENTITY.encode()+bytes([0])
 assert struct.unpack_from("<QQ",b,72)==(60,h), "wrong header or build hash"
 assert sha(a.profile)=="f60024f8eb6b89b0ecbe601ff5cc34c4d21963270d57fb95e446ff0b6a9986f3"
 before=shutil.disk_usage('/mnt/c').free; assert before>=20_000_000_000
 a.out.mkdir(parents=True,exist_ok=False)
 fixtures={"valid":b,"wrong-build":b[:80]+bytes([b[80]^1])+b[81:],
           "wrong-identity":bytes([b[0]^1])+b[1:],"legacy80":b[:80]+b[88:]}
 for name,data in fixtures.items(): (a.out/name).write_bytes(data)
 cpp = r"""
#include "t8_cache_io.h"
#include "shader_recompiler/profile.h"
#include <cassert>
#include <iostream>
extern "C" const char* lift_session_build(){ return "BUILD83"; }
int main(int argc,char** argv){
 static_assert(sizeof(T8::Cache::Header)==88);
 static_assert(sizeof(Shader::Profile)==60);
 std::vector<unsigned char> data;
 for(int i=1;i<argc;++i){
  auto result=T8::Cache::ReadDetailed(argv[i],data);
  assert((result==T8::Cache::ReadStatus::Hit)==(i==1));
  assert(i==1 ? data.size()==60 : data.empty());
  std::cout<<argv[i]<<" "<<T8::Cache::StatusName(result)<<std::endl;
 }
}
""".replace("BUILD83", BUILD)
 (a.out/"reader.cpp").write_text(cpp)
 command=["g++","-std=c++20","-D__SWITCH__","-I"+str(a.target_tree),
 "-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash",
 str(a.out/"reader.cpp"),"-o",str(a.out/"reader")]
 with (a.out/"compile.log").open("w") as log:
  subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
 run=subprocess.run([str(a.out/"reader"),*[str(a.out/n) for n in fixtures],str(a.out/"absent")],check=True,text=True,capture_output=True)
 (a.out/"reader.log").write_text(run.stdout)
 # Profile carries no serializer version. Verify destination source, never infer 478 from its size.
 serialization=a.target_tree/"video_core/renderer_vulkan/vk_pipeline_serialization.cpp"
 text=serialization.read_text()
 for name in ["ShaderBinaryVersion", "ShaderMetaVersion", "PipelineKeyVersion"]:
  assert "static constexpr u32 "+name+" = 478u;" in text
 after=shutil.disk_usage('/mnt/c').free
 receipt=dict(status="PASS profile header/read/rejection; BLOCKED native478 variant inputs",
 profile=str(a.profile),profile_sha256=sha(a.profile),build=BUILD,build_hash=f"{h:016x}",
 source_tree=str(a.target_tree),source_sha256={n:sha(a.target_tree/n) for n in ["t8_cache_io.h","t8_cache_identity.h","video_core/renderer_vulkan/vk_pipeline_serialization.cpp"]},
 reader_scope="host execution of exact Switch header; no GPU/pipeline or consumer fallback execution",
 required_remote_generation="/me1/t8-cache/CUSA19500/"+component+"/"+IDENTITY+"/profile-3023a3530f68fc66fc1f1a6e940b6a21/generation-0/",
 required_files=["listing with basename/size", "native478 .meta and associated c_*.key or g_*.key with complete referenced stage metas", "matching raw guest shader code and runtime/resource state in preserved corpus; identify program/permutation from native meta"],
 package_generated=False,coverage="zero generated variants; no total game coverage claim",
 disk_free_before=before,disk_free_after=after,command=command)
 (a.out/"result.json").write_text(json.dumps(receipt,indent=2)+chr(10))
 print(receipt["status"])
if __name__=="__main__": main()
