#!/usr/bin/env python3
"""Package a completed native generation unchanged; this does not compile shaders.

Run after the producer has closed/drained its cache. Switch acceptance also
requires the same target Profile, compiler ABI and build hash.
"""
import argparse
import ctypes
import hashlib
import json
import re
import struct
from pathlib import Path

MAX_BLOB = 64 * 1024 * 1024
MAX_FILES = 10000


def inspect_generation(generation):
    files = sorted(p for p in generation.iterdir()
                   if p.suffix in {".bin", ".spv", ".meta", ".key"}
                   and p.name != "vkpc.bin")
    if len(files) > MAX_FILES:
        raise ValueError("generation exceeds reader entry limit")
    rows = []
    identity = build_hash = None
    metas = set()
    binaries = set()
    for source in files:
        if len(source.name) > 96 or not re.fullmatch(r"[0-9a-z_.]+", source.name):
            raise ValueError("unsupported native filename")
        if not 88 < source.stat().st_size <= MAX_BLOB:
            raise ValueError("native file size exceeds reader limits")
        data = source.read_bytes()
        current = data[:65].rstrip(b"\0").decode("ascii")
        if not re.fullmatch(r"[0-9a-f]{64}", current):
            raise ValueError("invalid native identity")
        build = struct.unpack_from("<Q", data, 80)[0]
        if identity is None:
            identity, build_hash = current, build
        if current != identity or build != build_hash:
            raise ValueError("mixed native identity/build")
        if struct.unpack_from("<Q", data, 72)[0] != len(data) - 88:
            raise ValueError("requires current 88-byte header; re-export, never relabel")
        if source.suffix == ".bin" and source.name != "profile.bin":
            raise ValueError("only profile.bin is a native package binary blob")
        payload = data[88:]
        if source.suffix in {".meta", ".key"}:
            if len(payload) < 8 or struct.unpack_from("<I", payload)[0] != 478:
                raise ValueError("requires native serializer478")
        if source.suffix == ".meta":
            if len(payload) < 32 or struct.unpack_from("<I", payload, 4)[0] != 478:
                raise ValueError("requires binary serializer478")
            perm_hash, perm_idx = struct.unpack_from("<QQ", payload, 8)
            if source.name != f"0x{perm_hash:016x}.meta":
                raise ValueError("metadata filename/key mismatch")
            metas.add(perm_idx)
        if source.suffix == ".spv":
            if len(payload) < 20 or len(payload) % 4 or payload[:4] != bytes.fromhex("03022307"):
                raise ValueError("invalid native SPIR-V")
            if not re.fullmatch(r"0x[0-9a-f]{16}_[0-9]+", source.stem):
                raise ValueError("invalid native SPIR-V name")
            binaries.add(int(source.stem.rsplit("_", 1)[1]))
        rows.append((source, data))
    if not any(p.name == "profile.bin" for p, _ in rows):
        raise ValueError("missing Profile")
    if not metas or not binaries or not any(p.suffix == ".key" for p, _ in rows):
        raise ValueError("no reloadable native variants/pipeline keys")
    if not metas <= binaries:
        raise ValueError("metadata permutation has no SPIR-V candidate")
    return identity, build_hash, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("generation", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    identity, build_hash, files = inspect_generation(args.generation)
    class Hash(ctypes.Structure):
        _fields_ = [("low64", ctypes.c_uint64), ("high64", ctypes.c_uint64)]
    lib = ctypes.CDLL("libxxhash.so.0")
    lib.XXH3_128bits.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    lib.XXH3_128bits.restype = Hash
    args.output.mkdir(exist_ok=False)
    rows, receipt = [], []
    for source, data in files:
        # Fail rather than silently packaging a concurrently modified generation.
        if source.read_bytes() != data:
            raise ValueError("generation changed; close producer before packaging")
        h = lib.XXH3_128bits(data, len(data))
        rows.append(f"{source.name}\t{len(data)}\t{h.high64:016x}{h.low64:016x}")
        (args.output / source.name).write_bytes(data)
        receipt.append(dict(file=source.name, sha256=hashlib.sha256(data).hexdigest()))
    (args.output / "native.tsv").write_text("ME1_F952_NATIVE_V1\n" + identity + "\n" + "\n".join(rows) + "\n")
    (args.output / "provenance.json").write_text(json.dumps(dict(
        source=str(args.generation.resolve()), build_hash=f"{build_hash:016x}",
        files=receipt, scope="native producer output; target compatibility requires reader validation"),
        indent=2))
    print(len(rows), "native files")


if __name__ == "__main__":
    main()
