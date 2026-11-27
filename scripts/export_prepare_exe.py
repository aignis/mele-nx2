"""Export the committed frontend bytes; run under Linux against the release repository."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
p=argparse.ArgumentParser();p.add_argument("repo");p.add_argument("destination");a=p.parse_args()
repo=Path(a.repo);out=Path(a.destination)
assert not out.exists(), "Export must be new"
assert not subprocess.check_output(["git","-C",str(repo),"status","--porcelain"]), "Dirty source tree"
commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
files=["tools/prepare_exe.py","scripts/build-prepare-exe.ps1","scripts/prepare-exe-requirements.txt","scripts/export_prepare_exe.py","scripts/test_prepare_exe.py","docs/prepare-exe.txt"]
records={}
for name in files:
    data=subprocess.check_output(["git","-C",str(repo),"show",commit+":"+name])
    target=out/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    records[name]={"git_blob":subprocess.check_output(["git","-C",str(repo),"rev-parse",commit+":"+name],text=True).strip(),"git_blob_sha256":hashlib.sha256(data).hexdigest(),"export_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"bytes":len(data),"crlf":data.count(b"\r\n"),"lf":data.count(b"\n"),"line_ending_conversion":False}
info={"commit":commit,"files":records,"source_sha256":records[files[0]]["export_sha256"],"clean":True}
(out/"export.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")
print(commit)
