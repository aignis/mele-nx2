"""Forensic reference decoding; never convert or load legacy data as current."""
from pathlib import Path
import argparse, hashlib, json, struct, subprocess
r=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser()
ap.add_argument("--manifest",type=Path,default=Path("/home/icasula/e4-t798-meta-key-20261128/manifest.json"))
ap.add_argument("--output",type=Path,required=True)
a=ap.parse_args();a.output.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
manifest=json.loads(a.manifest.read_text())
files={};receipts=[]
for item in manifest["artifacts"]:
 p=Path(item["local"]);data=p.read_bytes()
 assert len(data)==item["size_local"]==item["size_remote"] and sha(data)==item["sha256"]
 declared=struct.unpack_from("<Q",data,72)[0]
 assert len(data)-declared==80
 files[p.suffix]=(p,data[80:])
 receipts.append(dict(file=str(p),remote=item["remote"],sha256=sha(data),header=80,identity=data[:65].rstrip(bytes([0])).decode()))
assert len({x["identity"] for x in receipts})==1
# Measure actual current Switch types with the same compile command as the bank.
cmd=json.loads((r/"out/t73/library/src__video_core__cache_storage.cpp.o.json").read_text())
cmd[cmd.index("-c")+1]=str(r/"tests/t799/layout.cpp")
cmd[cmd.index("-o")+1]=str(a.output/"layout.o")
cmd[cmd.index("-MF")+1]=str(a.output/"layout.d")
with (a.output/"compile.log").open("w") as log:subprocess.run(cmd,check=True,stdout=log,stderr=log)
nm=subprocess.check_output(["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm","-S","--defined-only",str(a.output/"layout.o")],text=True)
(a.output/"layout.nm").write_text(nm)
layout={s.split()[-1]:int(s.split()[1],16) for s in nm.splitlines() if len(s.split())==4 and s.split()[2]=="B"}
key=files[".key"][1];version,compute,reference=struct.unpack("<IIQ",key)
assert version==3 and compute==1 and files[".key"][0].name==f"c_0x{reference:016x}.key"
meta=files[".meta"][1]
meta_version,binary_version,perm_hash,perm_idx=struct.unpack_from("<IIQQ",meta)
assert (meta_version,binary_version)==(3,3) and reference==perm_hash
assert files[".meta"][0].name==f"0x{reference:016x}.meta"
binding=struct.unpack_from("<III",meta,24)
# Legacy bitset is length-prefixed. Its unique position bounds old RuntimeInfo.
hits=[i for i in range(36,len(meta)-136) if meta[i:i+8]==struct.pack("<Q",128) and set(meta[i+8:i+136])<={48,49}]
assert len(hits)==1
bit_offset=hits[0];legacy_runtime=bit_offset-36
bits=meta[bit_offset+8:bit_offset+136].decode()
cursor=bit_offset+136
def u64():
 global cursor
 value=struct.unpack_from("<Q",meta,cursor)[0];cursor+=8;return value
fetch_size=u64()
assert fetch_size==0, "sample has no fetch shader; refuse unknown archival schema"
counts={}
for label in ["vertex","buffer","image","fmask","sampler"]:
 count=u64();size=layout[label+"_bytes"];assert count<=128
 start=cursor;cursor+=count*size;assert cursor<=len(meta)
 counts[label]=dict(count=count,element_bytes=size,payload_sha256=sha(meta[start:cursor]))
info_start=cursor
pgm_hash=struct.unpack_from("<Q",meta,info_start+layout["info_hash_offset_plus_one"]-1)[0]
stage=struct.unpack_from("<I",meta,info_start+layout["info_stage_offset_plus_one"]-1)[0]
logical=struct.unpack_from("<I",meta,info_start+layout["info_logical_stage_offset_plus_one"]-1)[0]
assert stage==layout["compute_stage_plus_one"]-1 and logical==layout["compute_logical_plus_one"]-1
cursor+=layout["info_bytes"];flattened_words=u64();assert flattened_words<=65536
cursor+=flattened_words*4
flattened_size=struct.unpack_from("<I",meta,cursor)[0];cursor+=4
srt_words=u64();assert srt_words<=65536
srt=meta[cursor:cursor+srt_words*4];cursor+=srt_words*4
assert cursor==len(meta) and len(srt)==srt_words*4
combined=(pgm_hash ^ ((perm_idx+0x9e3779b9+(pgm_hash<<12)+(pgm_hash>>4)) & ((1<<64)-1)))
assert combined==perm_hash
expected=f"0x{pgm_hash:016x}_{perm_idx}.spv"
assert files[".spv"][0].name==expected
spv=files[".spv"][1];assert len(spv)%4==0
words=struct.unpack("<"+"I"*(len(spv)//4),spv)
assert words[0]==0x07230203 and words[1]==0x10600
index=5;entries=[];bindings={};sets={}
while index<len(words):
 length=words[index]>>16;op=words[index]&65535
 assert length>0 and index+length<=len(words)
 operands=words[index+1:index+length]
 if op==15:entries.append(dict(execution_model=operands[0],entry_id=operands[1]))
 if op==71 and len(operands)>=3:
  if operands[1]==33:bindings[operands[0]]=operands[2]
  if operands[1]==34:sets[operands[0]]=operands[2]
 index+=length
assert index==len(words) and any(x["execution_model"]==5 for x in entries)
result=dict(status="PASS exact sample linkage; REJECT direct reuse with current reader",
 manifest_sha256=sha(a.manifest.read_bytes()),receipts=receipts,
 current_layout=layout,current_layout_command=cmd,
 key=dict(version=version,is_compute=compute,meta=f"0x{reference:016x}.meta"),
 meta=dict(version=meta_version,binary_version=binary_version,perm_hash=f"{perm_hash:016x}",perm_idx=perm_idx,
 program_hash=f"{pgm_hash:016x}",stage=stage,logical_stage=logical,
 initial_bindings=dict(zip(["unified","buffer","user_data"],binding)),
 legacy_runtime_bytes=legacy_runtime,current_runtime_bytes=layout["runtime_bytes"],active_resource_bits=bits.count("1"),
 resources=counts,info_bytes=layout["info_bytes"],flattened_words=flattened_words,srt_flattened_words=flattened_size,
 srt_words=srt_words,srt_sha256=sha(srt),fully_consumed_bytes=cursor,
 interpretation="forensic legacy248/current resource+Info layout with exact cursor/hash checks; no current-runtime acceptance"),
 spirv=dict(file=expected,version="1.6",bound=words[3],entries=entries,
 descriptors=[dict(id=k,binding=v,descriptor_set=sets.get(k)) for k,v in sorted(bindings.items())]),
 references_complete=True,additional_files_needed_for_this_sample=[],
 incompatibilities=["All blobs have legacy80-byte headers without build_hash; current requires88.",
 "ShaderMeta/ShaderBinary/PipelineKey versions3; current requires478.",
 f"RuntimeInfo serialized extent {legacy_runtime} differs from current Switch ABI {layout['runtime_bytes']}.",
 "No build/scene runtime trace proves this specialization matches current gameplay."],
 decision="Need completed native generation emitted by current runtime/target Profile under the same build intended for reload. Do not rewrap, relabel, synthesize build_hash or patch versions.",
 minimum_physical=["Recorded current producer commit/build_id and T8_CACHE_DIR after clean-close/drain.",
 "Current native Profile plus one compute key, referenced meta and corresponding SPIR-V from that generation for initial exact-hit test.",
 "For scene coverage, all transitively referenced variants and keys of a defined scene with baseline/hit/reject counters and output comparison."],
 coverage="One compute specialization; no graphics keys or whole-scene coverage established.",
 no_profile_conversion=True,no_nro=True,no_ftp=True,no_build72_attribution=True)
(a.output/"result.json").write_text(json.dumps(result,indent=2))
print(result["status"]);print("Complete key -> meta -> SPIR-V:",expected)
print("Legacy/current RuntimeInfo:",legacy_runtime,layout["runtime_bytes"])
