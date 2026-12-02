#!/usr/bin/env python3
"""Cross-check a probe report against an independent vulkaninfo Profiles JSON."""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path


def verify(probe: dict, reference: dict, index: int = 0, reference_text: str | None = None) -> dict:
    checks = 0
    def check(value, expected, field):
        nonlocal checks
        if value != expected:
            raise ValueError(f"{field}: probe={value!r}, vulkaninfo={expected!r}")
        checks += 1

    check(probe["format"], "me1-sw2.vulkan-capabilities", "format")
    check(probe["version"], 1, "version")
    check(probe["scope"], "physical-device-query-only", "scope")
    check(probe["console_validated"], False, "console_validated")
    check(probe["validation_error_count"], 0, "validation_error_count")
    if index < 0 or index >= len(probe["devices"]):
        raise ValueError("probe device index is outside the report")
    device = probe["devices"][index]
    ref = reference["capabilities"]["device"]
    properties = ref["properties"]["VkPhysicalDeviceProperties"]
    check(device["name"], properties["deviceName"], "deviceName")
    for key in ("vendorID", "deviceID", "apiVersion", "driverVersion"):
        check(device[key], properties[key], key)
    for key, value in device["limits"].items():
        check(value, properties["limits"][key], "limits." + key)
    feature_checks = 0
    unqueried = []
    for key, value in device["features"].items():
        if value is None:
            unqueried.append(key)
            continue
        matches = [block[key] for block in ref["features"].values() if key in block]
        if not matches:
            raise ValueError(f"feature absent from vulkaninfo reference: {key}")
        for expected in matches:
            check(value, expected, "features." + key)
        feature_checks += 1
    check(set(device["extensions"]), set(ref["extensions"]), "device extension names")
    queues = ref["queueFamiliesProperties"]
    check(len(device["queue_families"]), len(queues), "queue family count")
    for q, expected in zip(device["queue_families"], queues):
        p = expected["VkQueueFamilyProperties"]
        check(q["count"], p["queueCount"], "queueCount")
        check(q["timestampValidBits"], p["timestampValidBits"], "timestampValidBits")
        for key, flag in (("graphics", "VK_QUEUE_GRAPHICS_BIT"), ("compute", "VK_QUEUE_COMPUTE_BIT"), ("transfer", "VK_QUEUE_TRANSFER_BIT")):
            check(q[key], flag in p["queueFlags"], "queueFlags." + key)
    for name, properties in device["formats"].items():
        p = ref["formats"][name]["VkFormatProperties"]
        for key, flag in (("sampled_optimal", "VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT"), ("color_attachment_optimal", "VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT"), ("depth_stencil_optimal", "VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT")):
            check(properties[key], flag in p["optimalTilingFeatures"], name + "." + key)
    if reference_text is not None:
        sections = reference_text.split("VkPhysicalDeviceMemoryProperties:")[1:]
        if index >= len(sections):
            raise ValueError("memory section missing from vulkaninfo text")
        heaps = re.findall(r"memoryHeaps\[(\d+)\]:\s*(.*?)(?=memoryHeaps\[|\Z)", sections[index].split("memoryTypes:")[0], re.S)
        check(len(device["memory_heaps"]), len(heaps), "memory heap count")
        local_bytes = 0
        for actual, (number, block) in zip(device["memory_heaps"], heaps):
            size = re.search(r"\bsize\s*=\s*(\d+)", block)
            if size is None:
                raise ValueError("memory heap size missing from vulkaninfo text")
            local = "MEMORY_HEAP_DEVICE_LOCAL_BIT" in block
            check(actual["bytes"], int(size[1]), f"memoryHeaps[{number}].size")
            check(actual["device_local"], local, f"memoryHeaps[{number}].device_local")
            if local:
                local_bytes += int(size[1])
        check(device["device_local_heap_bytes"], local_bytes, "device_local_heap_bytes")
    return dict(result="PASS", independent_checks=checks, device=device["name"], features_checked=feature_checks,
                features_not_queried=unqueried, formats_checked=len(device["formats"]),
                queue_families_checked=len(queues), validation_requested=probe["validation_requested"],
                validation_error_count=probe["validation_error_count"], console_validated=False,
                memory_cross_checked=reference_text is not None, note="Heap capacity is not a measurement of free memory or usable console RAM.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("probe", type=Path)
    ap.add_argument("reference", type=Path)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--reference-text", type=Path, help="vulkaninfo --text output, for memory heap comparison")
    args = ap.parse_args()
    try:
        text_reference = args.reference_text.read_text(encoding="utf-8-sig") if args.reference_text else None
        result = verify(json.loads(args.probe.read_text(encoding="utf-8-sig")), json.loads(args.reference.read_text(encoding="utf-8-sig")), args.index, text_reference)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        ap.exit(1, f"verify_report: {exc}\n")
    text = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
