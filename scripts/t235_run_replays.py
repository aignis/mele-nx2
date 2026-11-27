#!/usr/bin/env python3
"""One baseline/hit/profile-rejection pass with the same T171 executable."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
for arg in ("executable", "manifest", "output"):
    p.add_argument("--" + arg, type=Path, required=True)
p.add_argument("--target", default="0x56420000")
p.add_argument("--reference",type=Path,default=Path(__file__).resolve().parents[1]/"tests/t235/evidence/result.json")
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=False)
root = Path(__file__).resolve().parents[1]
exe = a.executable.resolve()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
exe_sha = sha(exe)
rows = []
for case in ("baseline", "hit", "reject"):
    d = a.output / case
    d.mkdir()
    cache = a.output / (case + "-cache")
    userdata = a.output / (case + "-userdata")
    userdata.mkdir()
    env = os.environ.copy()
    env.pop("ME1_T8_SHADER_PACKAGE", None)
    env.update(ME1_T8_CACHE_DIR=str(cache), XDG_DATA_HOME=str(userdata),
               VK_DRIVER_FILES="/usr/share/vulkan/icd.d/lvp_icd.json",
               LP_NUM_THREADS="1", SDL_AUDIO_DRIVER="dummy", SDL_VIDEODRIVER="x11")
    if case != "baseline":
        env["ME1_T8_SHADER_PACKAGE"] = str(a.output / ("package-valid" if case == "hit" else "package-reject"))
    with (d / "run.log").open("w") as log:
        result = subprocess.run(["xvfb-run", "-a", str(exe), str(a.manifest), a.target],
                                env=env, cwd=d, stdout=log, stderr=log, timeout=180)
    assert result.returncode == 0 and sha(exe) == exe_sha
    text = (d / "run.log").read_text()
    rgba = {p.name: dict(bytes=p.stat().st_size, sha256=sha(p)) for p in sorted(d.glob("*.rgba"))}
    assert len(rgba) == 3 and all(v["bytes"] == 1920*1080*4 for v in rgba.values())
    rows.append(dict(case=case, rc=result.returncode, exe_sha256=exe_sha,
                     translations=len(re.findall(r"CompileModule: Compiling ", text)),
                     package_reads=text.count("T235_PACKAGE hit="),
                     exact_hits=text.count("T235_SPECIALIZATION exact_hit"),
                     package_rejections=text.count("T235_PACKAGE rejected="),
                     translate_ns=sum(int(x) for x in re.findall(r"T235_TRANSLATE[^\n]*translate_ns=(\d+)",text)),
                     emit_ns=sum(int(x) for x in re.findall(r"T235_TRANSLATE[^\n]*emit_ns=(\d+)",text)),rgba=rgba))
    if case == "baseline":
        profiles = list(cache.rglob("profile.bin"))
        assert len(profiles) == 1
        generation = profiles[0].parent
        subprocess.run([sys.executable, str(root / "scripts/t235_make_package.py"),
                        str(generation), str(a.output / "package-valid")], check=True)
        mutated = a.output / "reject-generation"
        shutil.copytree(generation, mutated)
        profile = mutated / "profile.bin"
        data = bytearray(profile.read_bytes())
        data[-1] ^= 1  # Keep the identity and valid manifest checksum, change only Profile.
        profile.write_bytes(data)
        subprocess.run([sys.executable, str(root / "scripts/t235_make_package.py"),
                        str(mutated), str(a.output / "package-reject")], check=True)
(a.output / "comparison.json").write_text(json.dumps(rows, indent=2))
assert rows[0]["rgba"] == rows[1]["rgba"] == rows[2]["rgba"]
assert rows[0]["rgba"] == json.loads(a.reference.read_text())["rgba"], "RGBA changed versus preserved control1686"
assert rows[0]["translations"] == rows[2]["translations"] > 0
assert rows[1]["translations"] == 0 and rows[1]["package_reads"] > 0
assert "T235_PACKAGE rejected=profile-capabilities fallback=translate" in (a.output / "reject/run.log").read_text()
(a.output / "comparison.json").write_text(json.dumps(rows, indent=2))
print(json.dumps(dict(executable_sha256=exe_sha, cases=[{k:v for k,v in row.items() if k != "rgba"} for row in rows], rgba_identical=True), indent=2))
