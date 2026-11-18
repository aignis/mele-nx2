#!/usr/bin/env python3
"""Synthetic import identities and generated C lookup/rebinding tests; no game data."""
from __future__ import annotations

import copy
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_import_map as im


def fixture():
    data = bytearray(32)
    for off, address, slot in [(0, 0x1000, 0xA0), (16, 0x1010, 0xA8)]:
        data[off:off + 16] = b"\xff\x25" + struct.pack("<i", slot - address - 6) + b"\xcc" * 10
    segments = [dict(type=1, flags=5, vaddr=0x1000, file_size=32, offset=0)]
    def item(symbol, nid, at, kind, typ=7, addend=0):
        return dict(symbol=symbol, nid=nid, name=nid + "#A#B", vaddr=at, kind=kind, type=typ, addend=addend)
    imports = [item(1,"aBcDeFgHiJ-",0xA0,"jmprel"),item(2,"+bCdEfGhIjK",0xA8,"jmprel"),
               item(1,"aBcDeFgHiJ-",0x80,"reloc64",1,-8),item(3,"OBJECT00000",0x90,"reloc64",1)]
    stubs = [dict(guest_entry=0x1000,emitted_shim="_shim_unresolved_stub",source="code_000.s:2")]
    names = {"aBcDeFgHiJ-":"some_function", "+bCdEfGhIjK":"other_function", "OBJECT00000":"_Stdout"}
    info = {1:dict(type=2,size=0),2:dict(type=2,size=0),3:dict(type=1,size=0)}
    return bytes(data), segments, imports, stubs, names, info


def report():
    data, segments, imports, stubs, names, info = fixture()
    r = im.connect_imports(data, segments, imports, stubs, names)
    im.assign_identities(r, info)
    return r


class ImportMapTests(unittest.TestCase):
    def test_original_plt_and_negative_displacement(self):
        data, segments, imports, *_ = fixture()
        self.assertEqual(im.original_plt(data,segments,{x["vaddr"]:x for x in imports}),{0x1000:0xA0,0x1010:0xA8})
        self.assertEqual(im.plt_slot(data,segments,0x1000),0xA0)

    def test_missing_emission_is_explicit_not_an_implemented_shim(self):
        r = report()
        self.assertEqual([e["emitter_binding"] for e in r["entries"]],["unresolved","not_emitted"])
        self.assertEqual(r["jmprel_slots_without_plt"],[])
        self.assertIsNone(r["entries"][1]["emitted_shim"])

    def test_identity_shared_by_plt_and_function_pointer_slot(self):
        r = report()
        self.assertEqual(r["function_patches"],[dict(slot_vaddr=0x80,guest_identity=0x1000,addend=-8,type=1,symbol=1)])
        self.assertEqual(r["symbol_identities"][0]["host_symbol"],"_shim_nid_aBcDeFgHiJ_x2d")
        self.assertEqual(r["symbol_identities"][1]["host_symbol"],"_shim_nid__x2bbCdEfGhIjK")

    def test_data_is_not_assigned_a_callable_identity(self):
        r = report()
        obj = r["symbol_identities"][2]
        self.assertEqual(obj["kind"],1)
        self.assertIsNone(obj["guest_addr"])
        self.assertIsNone(obj["store_off"])
        self.assertIsNone(obj["host_symbol"])
        self.assertEqual(len(r["object_slots"]),1)
        self.assertEqual(r["object_slots"][0]["vaddr"],0x90)

    def test_dispatch_adapter_uses_exact_host_stub_names_and_no_objects(self):
        source=im.render_dispatch_c(report())
        self.assertIn("_shim_nid_aBcDeFgHiJ_x2d",source)
        self.assertIn("_shim_nid__x2bbCdEfGhIjK",source)
        self.assertIn("me1_function_dispatch_count = 2",source)
        self.assertNotIn("OBJECT00000",source)

    def test_duplicate_slots_rejected(self):
        data,seg,imports,stubs,names,_ = fixture()
        with self.assertRaisesRegex(ValueError,"duplicate import target"):
            im.connect_imports(data,seg,imports+[imports[0]],stubs,names)

    def test_function_without_guest_plt_rejected(self):
        r = report()
        r["pending_imports"].append(dict(symbol=4,nid="UNKNOWN0000",name="UNKNOWN0000#A#B",vaddr=0x98,kind="reloc64",type=1,addend=0,resolved_name=None))
        info = fixture()[-1] | {4:dict(type=2,size=0)}
        with self.assertRaisesRegex(ValueError,"no canonical guest PLT"):
            im.assign_identities(r,info)

    def test_unsupported_symbol_type_rejected(self):
        r = report()
        info = fixture()[-1]
        info[3]["type"] = 6
        with self.assertRaisesRegex(ValueError,"unsupported symbol type"):
            im.assign_identities(r,info)

    def test_corrupt_original_plt_rejected(self):
        data,seg,imports,stubs,names,_ = fixture()
        with self.assertRaisesRegex(ValueError,"not a RIP-relative PLT"):
            im.connect_imports(b"\x90"+data[1:],seg,imports,stubs,names)

    def test_macho_and_elf_shim_stubs(self):
        for body in [
            ["adrp x0, _shim_foo@PAGE","add x0, x0, _shim_foo@PAGEOFF","movz x1, #0x1234","movk x1, #0x1, lsl #16","b _recomp_call_shim"],
            ["adrp x0, _shim_foo","add x0, x0, :lo12:_shim_foo","movz x1, #0x1234","movk x1, #0x1, lsl #16","b _recomp_call_shim"],
        ]:
            self.assertEqual(im.parse_stub(0x11234,body,"test")["emitted_shim"],"_shim_foo")
            with self.assertRaisesRegex(ValueError,"x1 does not match"):
                im.parse_stub(0x11235,body,"test")

    def test_scan_ignores_normal_function_and_rejects_incomplete_stub(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"code_000.s"
            path.write_text("_fn_0x20:\n str x30, [sp, #-16]!\n ret\n_fn_0x1000:\n adrp x0, _shim_foo\n add x0, x0, :lo12:_shim_foo\n movz x1, #0x1000\n b _recomp_call_shim\n")
            self.assertEqual(len(im.scan_stubs(Path(tmp))),1)
            path.write_text("_fn_0x1000:\n adrp x0, _shim_foo\n")
            with self.assertRaisesRegex(ValueError,"incomplete shim"):
                im.scan_stubs(Path(tmp))

    def test_generated_c_lookup_and_safe_patch(self):
        compiler=shutil.which("clang")
        if not compiler:
            candidate=Path("C:/Program Files/LLVM/bin/clang.exe")
            compiler=str(candidate) if candidate.exists() else None
        if not compiler:
            self.skipTest("clang not installed; pure Python identity tests still run")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"import_map.h").write_text(im.HEADER)
            (root/"import_map.c").write_text(im.render_c(report()))
            (root/"test.c").write_text('''#include "import_map.h"
int main(void) {
    uint8_t guest[256]; unsigned i;
    const Me1Import *p = me1_import_by_entry(0x1000);
    if (!p || p->symbol != 1 || p->binding != ME1_IMPORT_UNRESOLVED) return 1;
    if (!me1_import_by_entry(0x1010) || me1_import_by_entry(0x1001) || me1_import_by_entry(0)) return 2;
    for (i=0; i<sizeof guest; ++i) guest[i]=0x5a;
    if (me1_apply_function_imports(guest, 0x81) != -1) return 3;
    for (i=0; i<sizeof guest; ++i) if (guest[i]!=0x5a) return 4;
    if (me1_apply_function_imports(guest, sizeof guest)) return 5;
    if (guest[0x80]!=0xf8 || guest[0x81]!=0x0f || guest[0x82]!=0) return 6;
    if (guest[0x90]!=0x5a || guest[0xa0]!=0x5a || guest[0xa8]!=0x5a) return 7;
    if (me1_apply_function_imports(0, sizeof guest)!=-1) return 8;
    return 0;
}
''')
            exe=root/("check.exe" if sys.platform=="win32" else "check")
            args=[compiler,"-std=c11","-Wall","-Wextra","-Werror","-pedantic",str(root/"import_map.c"),str(root/"test.c"),"-o",str(exe)]
            build=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(build.returncode,0,build.stdout+build.stderr)
            self.assertEqual(subprocess.run([str(exe)]).returncode,0)


if __name__ == "__main__":
    unittest.main()
