#!/usr/bin/env python3
"""Patch two f952 members in the supplied archive; retain every other member.

Use --pipeline-source to select an NRO32/33 overlay; omit it to preserve the
NRO19 pipeline and its runtime dependencies when composing independently on19.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
for arg in ("archive", "commands", "output"):
    p.add_argument("--" + arg, type=Path, required=True)
p.add_argument("--pipeline-source", type=Path)
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
a.output.mkdir(parents=True, exist_ok=False)
rows = json.loads(a.commands.read_text())
if isinstance(rows, dict):
    rows = rows["objects"]
commands = [row["command"] if isinstance(row, dict) else row[1] for row in rows]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
inc = a.output / "package-include"
inc.mkdir()
for name in ("t235_shader_package.h", "t245_shader_variant.h"):
    shutil.copyfile(root / "renderer/switch_videocore/include" / name, inc / name)
receipts = []
objects = []
for rel, overlay in [("cache_storage.cpp", "t235_package_overlay.py"),
                     ("renderer_vulkan/vk_pipeline_cache.cpp", "t245_variant_overlay.py")]:
    member = "src__video_core__" + rel.replace("/", "__") + ".o"
    candidates = [c.copy() for c in commands if "-c" in c and
                  (c[c.index("-c") + 1].endswith("/" + rel) or
                   c[c.index("-o") + 1].endswith("/" + member))]
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one compile command for {rel}, got {len(candidates)}")
    command = candidates[0]
    source = Path(command[command.index("-c") + 1])
    if "vk_pipeline_cache" in rel and a.pipeline_source:
        source = a.pipeline_source
    patched = a.output / Path(rel).name
    subprocess.run([sys.executable, str(root / "scripts" / overlay),
                    "--source", str(source), "--output", str(patched)], check=True)
    command[1:1] = ["-I" + str(inc)]
    command[command.index("-c") + 1] = str(patched)
    obj = a.output / member
    command[command.index("-o") + 1] = str(obj)
    with (a.output / (member + ".log")).open("w") as log:
        subprocess.run(command, stdout=log, stderr=log, check=True)
    objects.append(obj)
    receipts.append(dict(source=str(source), source_sha256=sha(source),
                         object_sha256=sha(obj), command=command))
ar = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar"
lib = a.output / "libshadps4_videocore_sw2.a"
shutil.copyfile(a.archive, lib)
subprocess.run([ar, "r", str(lib), *map(str, objects)], check=True)
subprocess.run([ar, "s", str(lib)], check=True)
names = subprocess.check_output([ar, "t", str(a.archive)], text=True).splitlines()
assert names == subprocess.check_output([ar, "t", str(lib)], text=True).splitlines()
changed = [n for n in names if subprocess.check_output([ar, "p", str(a.archive), n]) !=
           subprocess.check_output([ar, "p", str(lib), n])]
assert sorted(changed) == sorted(obj.name for obj in objects)
(a.output / "manifest.json").write_text(json.dumps(dict(
    base=str(a.archive), base_sha256=sha(a.archive), archive_sha256=sha(lib),
    changed_members=changed, objects=receipts), indent=2))
print("PASS two replaced members", sha(lib))
