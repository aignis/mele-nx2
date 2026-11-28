"""Build and exercise the bounded capture gate after the coordinated window opens."""
import argparse
import fcntl
import os
import re
import time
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
def space():
    ps="/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
    value=subprocess.check_output([ps,"-NoProfile","-Command","(Get-PSDrive -Name C).Free"],text=True).strip()
    free=int(value)
    print("C_FREE_BYTES",free,flush=True)
    if free<20*1024**3: raise RuntimeError("C: below 20 GiB; heavy work paused")
    return free
def reserve():
    bank=open("/home/icasula/qemu-bank.lock","a+")
    while True:
        try: fcntl.flock(bank,fcntl.LOCK_EX|fcntl.LOCK_NB);break
        except BlockingIOError:
            print("WAIT_BANK_BUSY",flush=True);time.sleep(10)
    while True:
        rows=[]
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():continue
            try:
                cmd=(d/"cmdline").read_bytes().split(b"\\0")
                exe=Path(os.fsdecode(cmd[0])).name
                if exe.startswith("qemu-") or re.fullmatch(r"(.*-)?(gcc|g\\+\\+|cc|cc1|cc1plus|as|ld|ld.bfd|lto1|lto-wrapper|clang|clang\\+\\+|ninja|make)(-[0-9.]+)?",exe):
                    rows.append(dict(pid=int(d.name),exe=exe))
            except (OSError,IndexError):pass
        if not rows:break
        print("WAIT_HEAVY",json.dumps(rows),flush=True);time.sleep(10)
    bank.seek(0);bank.truncate()
    json.dump(dict(owner="E2 T899 build and AA",pid=os.getpid()),bank);bank.flush()
    return bank
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--window-t898-released",action="store_true",required=True)
    p.add_argument("--runs",type=int,choices=[1,2],default=2)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    state=a.out/"integration.json"
    state.write_text(json.dumps(dict(status="PENDING_BUILD_AND_QEMU",equivalence_valid=False)))
    space_before=space()
    bank=reserve()
    space_after_reservation=space()
    artifact=ROOT/"out";artifact.mkdir(exist_ok=True)
    for name in ("lift-gen","pd3-gen","codex-imports"):
        target=Path("/home/icasula/e2-t72-all-in-one/out")/name
        link=artifact/name
        if not target.exists(): raise ValueError("missing exact72 dependency "+str(target))
        if not link.exists(): link.symlink_to(target,target_is_directory=True)
        if link.resolve()!=target.resolve(): raise ValueError("artifact link mismatch")
    subprocess.run([sys.executable,str(ROOT/"tests/t886/build72.py"),str(a.out/"build")],check=True)
    space_after_build=space()
    env=dict(os.environ,T899_BANK_FD=str(bank.fileno()))
    subprocess.run([sys.executable,str(ROOT/"tests/t886/run72.py"),"--build",
                    str(a.out/"build/build.json"),"--out",str(a.out/"run"),"--runs",str(a.runs)],check=True,env=env,pass_fds=(bank.fileno(),))
    space_after_runs=space()
    try:
        checks=[verify(a.out/f"run/{n}") for n in range(1,a.runs+1)]
        aa=compare(a.out/"run/1",a.out/"run/2") if a.runs==2 else None
        report=dict(status="INTEGRATION_EXECUTED_PENDING_REVIEW",runs=checks,aa=aa,
                    equivalence_valid=False,space_bytes=[space_before,space_after_reservation,
                                                        space_after_build,space_after_runs])
    except (ValueError,OSError,KeyError) as exc:
        state.write_text(json.dumps(dict(status="INTEGRATION_REJECTED",error=str(exc),
                                         equivalence_valid=False),indent=2)+"\n")
        raise
    state.write_text(json.dumps(report,indent=2)+"\n")
    bank.seek(0);bank.truncate();json.dump(dict(owner=None,previous_owner="E2 T899",status="released"),bank);bank.flush();bank.close()
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
