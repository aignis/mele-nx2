"""Exercise the real T73 generation plus isolated damaged copies; preserve evidence."""
from pathlib import Path
import importlib.util, json, subprocess, sys, shutil, hashlib
r=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("exporter",r/"scripts/t235_make_package.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
o=Path(sys.argv[1]) if len(sys.argv)>1 else r/"out/t794";o.mkdir(exist_ok=False)
source=next((r/"out/t73/replays/baseline-explicit/cache").rglob("generation-0"))
identity,build,rows=m.inspect_generation(source)
subprocess.run([sys.executable,str(r/"scripts/t235_make_package.py"),str(source),str(o/"package")],check=True)
assert all((o/"package"/p.name).read_bytes()==data for p,data in rows)
results=[]
# The real PC baseline's files remain untouched; each negative has its own copy.
for case in ["mixed-build","missing-variants","old-header","metadata-key"]:
 d=o/case;shutil.copytree(source,d)
 if case=="mixed-build":
  p=next(d.glob("*.spv"));data=bytearray(p.read_bytes());data[80]^=1;p.write_bytes(data)
 elif case=="missing-variants":
  for p in d.glob("*.spv"):p.unlink()
 elif case=="old-header":
  p=d/"profile.bin";data=p.read_bytes();p.write_bytes(data[:80]+data[88:])
 else:
  p=next(d.glob("*.meta"));data=bytearray(p.read_bytes());data[96]^=1;p.write_bytes(data)
 try:m.inspect_generation(d)
 except ValueError as e:results.append(dict(case=case,rejected=str(e)))
 else:raise AssertionError(case)
# Existing real replay uses package-explicit; select freshly exported bytes under
# its same native identity without modifying the old package or previous receipts.
runner=(r/"tests/t73/replay.py").read_text()
runner=runner.replace("r=Path(__file__).resolve().parents[2]",f"r=Path({str(r)!r})")
runner=runner.replace("o/('package-explicit' if 'explicit' in case else 'package-valid')",f"Path({str(o/"package")!r})")
(o/"replay.py").write_text(runner)
subprocess.run([sys.executable,str(o/"replay.py"),"hit-"+o.name],check=True,stdout=(o/"replay-summary.json").open("w"))
hit=json.loads((r/"out/t73/replays"/("hit-"+o.name)/"result.json").read_text())
baseline=json.loads((r/"out/t73/replays/baseline-explicit/result.json").read_text())
assert hit["translations"]==0 and hit["reuse"]>0
assert hit["binary_sha256"]==baseline["binary_sha256"]
for name in hit["images"]:
 assert (r/"out/t73/replays"/("hit-"+o.name)/name).read_bytes()==(r/"out/t73/replays/baseline-explicit"/name).read_bytes()
(o/"result.json").write_text(json.dumps(dict(status="PASS PC export/reload; not Switch physical acceptance",
 source=str(source),files=len(rows),negative=results,hit=hit),indent=2))
print("PASS native export, four rejections, zero translations and full RGBA equality")
