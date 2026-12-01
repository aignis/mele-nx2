from pathlib import Path
import json,hashlib,subprocess,zipfile,difflib,datetime
O=Path("V:/masseffect/me1-sw2/out/cached-upload-on133")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for member in ["src__video_core__buffer_cache__buffer.cpp.o","src__video_core__buffer_cache__buffer_cache.cpp.o","src__video_core__renderer_vulkan__vk_rasterizer.cpp.o","backend.cpp.o"]:
 rec=json.loads((O/(member+".receipt.json")).read_text());assert rec["compile_returncode"]==0
 assert sha(O/member)==rec["object"]["sha256"]
 for e in rec["sources"]+rec["headers"]:assert e["sha256_before"]==e["sha256_after"]==e["git_blob_sha256"]
 assert not set(rec["depfile"]["headers_discovered"])-{e["local_path"] for e in rec["headers"]}
 rows.append(dict(retained_from_t1695=(member=="backend.cpp.o"),member=member,path="out/cached-upload-on133/"+member,sha256=rec["object"]["sha256"],bytes=rec["object"]["size_bytes"],source_commit=rec["sources"][0]["commit"],receipt="out/cached-upload-on133/"+member+".receipt.json",header_count=len(rec["headers"]),duration_s=rec["duration_s"],receipt_digest_sha256=rec["receipt_digest_sha256"]))
(O/"build-result.json").write_text(json.dumps(dict(status="PASS_THREE_CHANGED_ONE_RETAINED",objects=rows,full_rebuild=False),indent=2))
base={}
with zipfile.ZipFile("V:/masseffect/me1-sw2/out/coherent-frame-inventory/sources.zip") as z:
 for n in ["buffer.cpp","buffer_cache.cpp","vk_rasterizer.cpp","t8_dirty_scanner.h"]:base[n]=z.read("renderer/"+n)
base["backend.cpp"]=subprocess.check_output(["wsl","-d","Ubuntu","--","cat","/home/icasula/e2-t1404-merged/source/backend.cpp"])
base["video_core/buffer_cache/buffer.h"]=Path("V:/masseffect/me1-sw2/out/t1367-compose118/candidate-inputs/source/video_core/buffer_cache/buffer.h").read_bytes()
patch=[]
for p in (O/"source").rglob("*"):
 if not p.is_file():continue
 n=p.relative_to(O/"source").as_posix();old=base.get(n,b"")
 patch.extend(difflib.unified_diff(old.decode("utf-8-sig").splitlines(True),p.read_bytes().decode("utf-8-sig").splitlines(True),fromfile="a/"+n,tofile="b/"+n))
(O/"delta.patch").write_text("".join(patch))
assert json.loads((O/"telemetry-bank-result.json").read_text())["status"]=="PASS"
assert json.loads((O/"bank-result.json").read_text())["status"]=="PASS"
assert "PASS:" in (O/"allocation-bank.log").read_text()
validation=dict(task="T1698 (contador de staging)",status="PASS_HOST_AND_CHANGED_OBJECTS",objects=rows,abi=dict(version=1,size=48,xxh3_offset=32,frames_offset=40),tests=["C/C++ ABI layout and real exported renderer definitions","OFF and ON literal guest Scan preserves hashes/counters without staging-byte increments",
"actual staging hashes count pages only; unrelated/unread Upload excluded","skipped unknown pages and incomplete tail excluded","bytes remain unpublished until completed present endpoint","5000 concurrent endpoints with untorn bytes/frame pairs","configure invalid values and post-seal rejected","effective/type/fallback derive only from allocations with actual staging reads; temporaries and real mixtures tested","reference OFF and ON ring, temporary flush, alignment, pinning and retirement"],limits=["VMA/GPU boundaries mocked in host tests","Physical UI connection and verification belong to E1/composition","No physical GPU cache or performance validation","No changes to Download: known invalidate-before-GPU-copy defect remains"],telemetry_scope="Only actual OnUploadStaged XXH3 calls; guest Scan and other hashes excluded")
(O/"validation.json").write_text(json.dumps(validation,indent=2))
with zipfile.ZipFile(O/"delta.zip","w",zipfile.ZIP_DEFLATED) as z:
 for p in (O/"source").rglob("*"):
  if p.is_file():z.write(p,p.relative_to(O))
 for n in ["delta.patch","usage.txt","telemetry-limits.txt","download-current-defect.txt","telemetry-bank-result.json","telemetry-bank.log","bank-result.json","bank.log","allocation-bank.log","validation.json","build-result.json"]:z.write(O/n,n)
recipe=json.loads((O/"t1690-preserved/compose-recipe.json").read_text())
original={"backend.cpp.o":"c02165bf47ebee8fe99ff3c467be0f8b9f9622745f7093a20cdf6d6302f74d5b","src__video_core__renderer_vulkan__vk_rasterizer.cpp.o":"6e464ddeeac34670be0ac88071bc34a3dccdcd67aca228c6c072ffef83b38e1b"}
for x in recipe["objects"]:original[x["member"]]=x["replaces_sha256"]
for row in rows:row["replaces_sha256"]=original[row["member"]]
recipe.update(task="T1698 (contador de staging)",ready=True,status="STAGING_SCOPE_CORRECTED_THREE_CHANGED_BACKEND_RETAINED",objects=rows,option=dict(default="OFF each process",configure="me1_cached_configure(0/1) from selector before renderer init; no SD flag read",seal="start of lift_vc_init and before UniqueBuffer::Create; late configure returns 0",snapshot="me1_cached_snapshot exact telemetry-contract.h v1, coherent last-completed-present bytes/frames",log="E1 CACHED_CONFIG/CACHED_WINDOW via overlay logger; cached ring allocation details in cached-upload1690.log",scope="only UploadCopies with dirty scanner uses candidate ring",ring_bytes=16777216),abi_contract="out/cached-upload-on133/telemetry-contract.h",telemetry_limits="out/cached-upload-on133/telemetry-limits.txt",current_download_defect="out/cached-upload-on133/download-current-defect.txt",ui_connection="E1 owns selector/overlay C objects; not modified or compiled by E3",tests=["out/cached-upload-on133/telemetry-bank-result.json","out/cached-upload-on133/bank-result.json","out/cached-upload-on133/allocation-bank.log"],preserved_t1690="out/cached-upload-on133/t1690-preserved/delivery.zip",preserved_t1695="out/cached-upload-on133/t1695-preserved/delivery.zip",utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
recipe["preserved_t1695_sha256"]=sha(O/"t1695-preserved/delivery.zip")
recipe["retained_backend_check"]="out/cached-upload-on133/backend-retained-check.json"
recipe["recompiled_objects"]=[row["member"] for row in rows if row["member"]!="backend.cpp.o"]
recipe["retained_objects"]=[row["member"] for row in rows if row["member"]=="backend.cpp.o"]
recipe["composition"]=["Use exact base 133 runtime/corpus/driver with no profiler and original overlay plus E1 UI delta","Verify old member hashes then replace exactly four renderer members in an independent copy of base_archive; deterministic ar/ranlib","Add E1 selector/overlay object delta and exact ABI contract; do not compose from T1690 old flag recipe","Check_nro with new object receipts and explicit inherited hash coverage; no global provenance PASS","Incremental ISA and review of changed renderer/UI objects and linked code precede FTP"]
recipe["limitations"]=["ON adds a lazy 16 MiB ring: capacity, pressure, VMA block and lifetime changes prevent attributing gains exclusively to cache","Effective/type/fallback only reflect actual OnUploadStaged reads, including temporary/fallback allocations; real mixtures report UNKNOWN","Known current Download invalidation ordering defect remains unchanged and is documented","Hash byte scope is actual OnUploadStaged only; guest Scan, texture and pipeline hashes excluded","Inherited base objects preserved by hash without compiler source provenance; no global provenance PASS","No physical test, NRO or FTP; E1 UI is separate"]
recipe["files"]={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in O.iterdir() if p.is_file() and p.name!="compose-recipe.json" and not p.name.startswith("overlay") and not p.name.startswith("test_cached")}
(O/"compose-recipe.json").write_text(json.dumps(recipe,indent=2));print("READY renderer",[(x["member"],x["sha256"]) for x in rows])
