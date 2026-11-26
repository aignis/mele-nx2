#!/usr/bin/env python3
"""Build one T171 replay with the selected f952 pipeline and offline importers."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
for arg in ("commands", "pipeline-source", "output", "link-cwd"):
    p.add_argument("--" + arg, required=True, type=Path)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=False)
root = Path(__file__).resolve().parents[1]
commands = json.loads(a.commands.read_text())
replacements = {}
receipt = []
for name, script in [("cache_storage", "t235_package_overlay.py"),
                     ("pipeline_cache", "t245_variant_overlay.py")]:
    c = next(c.copy() for n, c in commands if n == name)
    source = a.pipeline_source if name == "pipeline_cache" else Path(c[c.index("-c")+1])
    patched = a.output / (name + ".cpp")
    subprocess.run([sys.executable, str(root / "scripts" / script), "--source", str(source),
                    "--output", str(patched)], check=True)
    original = c[c.index("-o")+1]
    c[1:1] = ["-I" + str(root / "renderer/switch_videocore/include")]
    c[c.index("-c")+1] = str(patched)
    obj = a.output / (name + ".o")
    c[c.index("-o")+1] = str(obj)
    with (a.output / (name + "-build.log")).open("w") as log:
        subprocess.run(c, stdout=log, stderr=log, check=True)
    replacements[original] = str(obj)
    receipt.append([name, c])
link = [replacements.get(x, x) for x in commands[-1][1]]
link[link.index("-o")+1] = str(a.output / "replay")
with (a.output / "link.log").open("w") as log:
    subprocess.run(link, cwd=a.link_cwd, stdout=log, stderr=log, check=True)
receipt.append(["link", link])
(a.output / "pc-commands.json").write_text(json.dumps(receipt, indent=2))
