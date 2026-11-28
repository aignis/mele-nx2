"""Audit downloaded physical Profiles without relabelling or touching SD."""
from pathlib import Path
import argparse, ctypes, hashlib, json, re, subprocess
r=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser()
ap.add_argument("--inventory",type=Path,default=Path("/home/icasula/e4-sd-shader-inventory-20261128"))
ap.add_argument("--output",type=Path,required=True)
a=ap.parse_args();a.output.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((a.inventory/"artifacts/manifest.json").read_text())
inventory=json.loads((a.inventory/"inventory.json").read_text())
tree=r/"out/t73/library/tree"
profile_source=tree/"shader_recompiler/profile.h"
fields=re.findall(r"^    (u32|bool) (\w+)\{",profile_source.read_text(),re.M)
class Profile(ctypes.LittleEndianStructure):
 _fields_=[(name,ctypes.c_uint32 if t=="u32" else ctypes.c_bool) for t,name in fields]
assert ctypes.sizeof(Profile)==60
identity=re.search(r'#ifdef __SWITCH__\s+#define T8_CACHE_ID "([0-9a-f]+)"',(tree/"t8_cache_identity.h").read_text())[1]
rows=[]
paths=[]
for item in manifest["artifacts"]:
 p=Path(item["local"]);data=p.read_bytes();assert sha(p)==item["sha256"]
 assert len(data)==item["remote_size"]==item["local_size"]==140
 payload_size=int.from_bytes(data[72:80],"little")
 assert payload_size==60
 header_size=len(data)-payload_size
 assert header_size==80
 payload=data[header_size:]
 decoded=Profile.from_buffer_copy(payload)
 rows.append(dict(file=str(p),remote=item["remote"],sha256=sha(p),
  identity=data[:65].rstrip(bytes([0])).decode(),identity_matches_current=data[:64].decode()==identity,
  file_bytes=len(data),payload_bytes=payload_size,header_bytes=header_size,
  missing_build_hash=True,header_compatible=False,profile_fields={n:getattr(decoded,n) for t,n in fields},
  payload_sha256=hashlib.sha256(payload).hexdigest()))
 paths.append(str(p))
command=["g++","-std=c++20","-D__SWITCH__","-I"+str(tree),
 "-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash",
 str(r/"tests/t791/profile_reader.cpp"),"-o",str(a.output/"reader")]
subprocess.run(command,check=True)
target_command=json.loads((r/"out/t73/library/src__video_core__cache_storage.cpp.o.json").read_text())
target_command[target_command.index("-c")+1]=str(r/"tests/t791/profile_reader.cpp")
target_command[target_command.index("-o")+1]=str(a.output/"reader-switch.o")
target_command[target_command.index("-MF")+1]=str(a.output/"reader-switch.d")
subprocess.run(target_command,check=True)
test=subprocess.check_output([str(a.output/"reader"),str(a.output/"reader-control"),*paths],text=True)
(a.output/"reader.log").write_text(test)
result=dict(status="PASS audit; none of the five Profiles is directly compatible with current 88-byte reader",
 inventory_sha256=sha(a.inventory/"inventory.json"),manifest_sha256=sha(a.inventory/"artifacts/manifest.json"),
 source_profile_sha256=sha(profile_source),reader_test="host execution of __SWITCH__ header branch; not Switch physical execution",
 compiler=command,switch_compile=target_command,profiles=rows,
 profile_differences={key:[rows[0]["profile_fields"][key],next(x for x in rows if x["identity_matches_current"])["profile_fields"][key]] for key in rows[0]["profile_fields"] if rows[0]["profile_fields"][key]!=next(x for x in rows if x["identity_matches_current"])["profile_fields"][key]},metadata_pending="E4 collecting original .meta and .key from matching identity; no versions inferred from counts",
 minimal_request=dict(generation="/me1/t8-cache/CUSA19500/"+identity+"/profile-3023a3530f68fc66fc1f1a6e940b6a21/generation-0/",
 files=["profile.bin (already sealed; do not duplicate)", "one complete .meta plus basename", "one c_*.key (prefer compute for unambiguous stage reference)", "corresponding <program_hash>_<perm_idx>.spv after decoding meta", "listing with names/sizes and retrieval SHA256 receipts"],
 requirements="Version478 meta and key; matching program/permutation references and binding/runtime data. Original80-byte files cannot be used unchanged; do not synthesize build_hash or relabel.",
 fallback="If legacy generation fails, capture completed current-runtime native generation with build_id/commit/identity and clean-close receipt; then package and reload in that same build. Full scene coverage requires all referenced meta/SPIR-V and keys, not a single sample."),
 no_nro=True,no_ftp=True,no_build72_attribution=True)
(a.output/"result.json").write_text(json.dumps(result,indent=2))
print(result["status"]);print("Current-identity matches:",sum(x["identity_matches_current"] for x in rows))
print("Profile payload groups:",len(set(x["payload_sha256"] for x in rows)))
