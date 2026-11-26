#!/usr/bin/env python3
"""Audit p11 provenance and T203 importability without Vulkan or QEMU.

Source equivalence is evidence of compatibility, not a replacement for a fresh
physical profile. Synthetic compile probes are never relabeled as native blobs.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
for arg in ("profile", "identity-header", "old-pipeline", "current-pipeline",
            "old-log", "current-log", "validated", "output"):
    p.add_argument("--" + arg, required=True, type=Path)
p.add_argument("--current-profile", type=Path)
a = p.parse_args()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def profile_constructor(path):
    text = path.read_text()
    begin = text.index("    profile = Shader::Profile{")
    return text[begin:text.index("\n    };", begin)+7]
def driver_info(path):
    text = path.read_text(errors="replace")
    drivers = sorted(set(re.findall(r"GPU_Vulkan_Driver: ([^\n]+)", text)))
    subgroups = sorted(set(re.findall(r"Physical device subgroup size (\d+)", text)))
    extensions = sorted(set(re.findall(r"GPU_Vulkan_Extensions: ([^\n]+)", text)))
    return dict(drivers=drivers, subgroups=subgroups, extension_lists=extensions)
data = a.profile.read_bytes()
assert len(data) >= 80 and int.from_bytes(data[72:80], "little") == len(data)-80
identity = data[:65].rstrip(b"\0").decode()
header_ids = re.findall(r'#define T8_CACHE_ID "([0-9a-f]{64})"', a.identity_header.read_text())
assert header_ids
rows = [json.loads(line) for line in a.validated.read_text().splitlines()]
valid = [row for row in rows if row.get("spirv", {}).get("ok")]
importable = [row for row in valid if row.get("nro_importable") is True]
kind_counts = dict(Counter(row.get("artifact_kind", "unspecified") for row in valid))
old_driver = driver_info(a.old_log)
current_driver = driver_info(a.current_log)
result = dict(profile_sha256=sha(a.profile), payload_bytes=len(data)-80, identity=identity,
    switch_header_identity=header_ids[0], identity_equal=identity==header_ids[0],
    profile_constructor_equal=profile_constructor(a.old_pipeline)==profile_constructor(a.current_pipeline),
    driver_log_equal=old_driver==current_driver,
    old_driver=old_driver, current_driver=current_driver,
    physical_profile_bytes_equal=(a.current_profile.read_bytes()==data) if a.current_profile else None,
    fresh_profile_required_for_physical_acceptance=a.current_profile is None,
    coverage=dict(records=len(rows), spirv_valid=len(valid), importable_native=len(importable),
                  artifact_kinds=kind_counts),
    sd_native_package_bytes=0 if not importable else None,
    package_generated=False,
    bulk_blocker="T203 synthetic SPIR-V lacks native ShaderMeta, exact runtime/bindings and target-profile variants" if not importable else "Run native variant exporter",
    input_sha256={str(path):sha(path) for path in [a.profile,a.identity_header,a.old_pipeline,a.current_pipeline,a.old_log,a.current_log,a.validated]})
a.output.write_text(json.dumps(result, indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in ("old_driver","current_driver","input_sha256")}, indent=2))
