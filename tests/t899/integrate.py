"""One full harness build/run after T898 release; never an A/A benchmark."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests/t886"))
from equivalence import load, compare
def verify(case):
    case=Path(case)
    captured=load(case)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        absent=compare(case,tmp)
        if absent["status"]!="BLOCKED_CAPTURE": raise ValueError("missing capture accepted")
        text="\n".join(x for x in (case/"qemu.log").read_text().splitlines()
                       if not x.startswith("T886_MAIN_PROGRESS "))+"\n"
        (tmp/"qemu.log").write_text(text)
        obj=json.loads((case/"capture.json").read_text())
        obj["log_sha256"]=hashlib.sha256(text.encode()).hexdigest()
        (tmp/"capture.json").write_text(json.dumps(obj))
        no_checkpoint=compare(case,tmp)
        if no_checkpoint["status"]!="BLOCKED_CAPTURE" or "progress" not in no_checkpoint["error"]:
            raise ValueError("missing checkpoint not rejected for correct reason")
    return dict(status="END_TO_END_INTEGRATION_ONLY",submits=len(captured["submits"]),
                events=len(captured["events"]),captured_bytes=captured["captured_bytes"],
                missing_capture=absent,missing_checkpoint=no_checkpoint,
                equivalence_valid=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--window-t898-released",action="store_true",required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    state=a.out/"integration.json"
    state.write_text(json.dumps(dict(status="PENDING_BUILD_AND_QEMU",equivalence_valid=False)))
    artifact=ROOT/"out";artifact.mkdir(exist_ok=True)
    for name in ("lift-gen","pd3-gen","codex-imports"):
        target=Path("/home/icasula/e2-t72-all-in-one/out")/name
        link=artifact/name
        if not target.exists(): raise ValueError("missing exact72 dependency "+str(target))
        if not link.exists(): link.symlink_to(target,target_is_directory=True)
        if link.resolve()!=target.resolve(): raise ValueError("artifact link mismatch")
    subprocess.run([sys.executable,str(ROOT/"tests/t886/build72.py"),str(a.out/"build")],check=True)
    subprocess.run([sys.executable,str(ROOT/"tests/t886/run72.py"),"--build",
                    str(a.out/"build/build.json"),"--out",str(a.out/"run"),"--runs","1"],check=True)
    try: report=verify(a.out/"run/1")
    except (ValueError,OSError,KeyError) as exc:
        state.write_text(json.dumps(dict(status="INTEGRATION_REJECTED",error=str(exc),
                                         equivalence_valid=False),indent=2)+"\n")
        raise
    state.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
