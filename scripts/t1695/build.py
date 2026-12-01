from pathlib import Path
import subprocess,sys,os,json,hashlib,concurrent.futures,datetime,shutil
R=Path(__file__).resolve().parent;W=R.parents[1]
O=Path("/mnt/v/masseffect/me1-sw2/out/cached-upload-on133")
os.environ["GIT_DIR"]="/mnt/v/masseffect/me1-sw2/.git"
repo="/mnt/v/masseffect/me1-sw2"
commit=subprocess.check_output(["git","rev-parse","entrega/t1695-cached-telemetry"],text=True).strip()
sys.path.insert(0,str(W/"scripts/t1690"));import compile_with_receipt as wrapper
plans=json.loads((O/"build-plan.json").read_text())
# Batch read committed blobs; wrapper still compares every local input before/after.
paths=set()
for p in plans:
 paths.add("scripts/t1695/source/"+p["source"])
 paths.update(x[0] for x in p["headers"])
request="".join(commit+":"+path+"\n" for path in sorted(paths))
raw=subprocess.check_output(["git","cat-file","--batch"],input=request.encode())
import io
stream=io.BytesIO(raw);cache={}
for path in sorted(paths):
 header=stream.readline().decode().strip().split();assert len(header)==3 and header[1]=="blob",(path,header)
 b=stream.read(int(header[2]));assert stream.read(1)==b"\n"
 cache[path]=(header[0],hashlib.sha256(b).hexdigest())
print("Committed input blobs checked",len(cache),flush=True)
wrapper._git_blob_info=lambda repo,c,gp:cache[gp]
def run(p):
 cmd=p["command"];obj=cmd[cmd.index("-o")+1];dep=cmd[cmd.index("-MF")+1]
 rec,rc,out,err=wrapper.compile_with_receipt(object_path=obj,object_name=p["member"],receipt_path=str(O/(p["member"]+".receipt.json")),command=cmd,source_repo=repo,source_commit=commit,sources=[("scripts/t1695/source/"+p["source"],str(O/"source"/p["source"]))],headers=[tuple(h) for h in p["headers"]],depfile=dep)
 (O/(p["member"]+".log")).write_text(out+err)
 if rc:print(p["source"],err[-3000:]);raise RuntimeError("compile failed")
 for row in rec["sources"]+rec["headers"]:
  assert row["sha256_before"]==row["sha256_after"]==row["git_blob_sha256"],row["local_path"]
 shutil.copy2(obj,O/p["member"])
 print(p["source"],"PASS",rec["object"]["sha256"],flush=True)
 return dict(member=p["member"],sha256=rec["object"]["sha256"],receipt=p["member"]+".receipt.json",duration_s=rec["duration_s"],headers=len(rec["headers"]))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: results=list(ex.map(run,plans))
(O/"build-result.json").write_text(json.dumps(dict(commit=commit,status="PASS_CHANGED_OBJECTS_ONLY",objects=results,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
