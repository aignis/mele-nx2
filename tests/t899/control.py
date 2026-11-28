"""Short QEMU reader/ABI control. Never launches the game."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from integrate import reserve, space
ROOT=Path(__file__).resolve().parents[2]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    before=space();bank=reserve()
    rows=[]
    try:
        after_reservation=space()
        binary=a.out/"read-control"
        commands=[["aarch64-linux-gnu-gcc","-O2","-g","-Wall","-Wextra","-Werror","-static",
                   str(ROOT/"tests/t899/read_control.c"),"-o",str(binary)],
                  ["qemu-aarch64-static",str(binary)]]
        for index,cmd in enumerate(commands):
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
            log=a.out/f"{index}.log";log.write_text(result.stdout+result.stderr)
            rows.append(dict(command=cmd,rc=result.returncode,log=str(log)))
            if result.returncode:break
        after=space()
        receipt=dict(status="PASS" if len(rows)==2 and not rows[-1]["rc"] else "REJECTED",
          commands=rows,space_bytes=[before,after_reservation,after],
          source_sha256={name:hashlib.sha256((ROOT/"tests/t899"/name).read_bytes()).hexdigest()
                         for name in ["bounded_read.h","read_control.c","capture.c"]},
          game_executed=False,equivalence_valid=False)
        (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
        print(json.dumps(receipt,indent=2),flush=True)
        if receipt["status"]!="PASS":raise SystemExit(1)
    finally:
        bank.seek(0);bank.truncate();json.dump(dict(owner=None,previous_owner="E2 T899 reader control",status="released"),bank);bank.flush();bank.close()
if __name__=="__main__":main()
