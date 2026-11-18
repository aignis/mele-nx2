#!/usr/bin/env python3
"""Test portable /app0 VFS and offline asset catalogs without game data."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_asset_index as ai

HARNESS = r'''
#include "asset_index.h"
#include <limits.h>
#include <stdio.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"VFS check failed at line %d\n",__LINE__); return 1; } } while (0)
static int normalize_tests(void) {
    char key[ME1_VFS_PATH_MAX], too_long[ME1_VFS_PATH_MAX+1];
    CHECK(me1_vfs_normalize("/APP0/BioGame\\CookedOrbis/../Config/./Test.ini",key,sizeof key)==0);
    CHECK(!strcmp(key,"biogame/config/test.ini"));
    CHECK(me1_vfs_normalize("BioGame\\CookedOrbis\\Mixed.xxx",key,sizeof key)==0);
    CHECK(!strcmp(key,"biogame/cookedorbis/mixed.xxx"));
    CHECK(me1_vfs_normalize("/app0////BioGame//Config/../CookedOrbis/Mixed.xxx",key,sizeof key)==0);
    CHECK(!strcmp(key,"biogame/cookedorbis/mixed.xxx"));
    CHECK(me1_vfs_normalize("/app0/../../secret",key,sizeof key)==ME1_VFS_INVALID);
    CHECK(me1_vfs_normalize("../secret",key,sizeof key)==ME1_VFS_INVALID);
    CHECK(me1_vfs_normalize("/savedata/a",key,sizeof key)==ME1_VFS_MOUNT);
    CHECK(me1_vfs_normalize("C:\\Windows\\a",key,sizeof key)==ME1_VFS_INVALID);
    CHECK(me1_vfs_normalize("/app0/a?",key,sizeof key)==ME1_VFS_INVALID);
    CHECK(me1_vfs_normalize("/app0/caf\xc3\xa9",key,sizeof key)==ME1_VFS_INVALID);
    CHECK(me1_vfs_normalize("/app0/ab",key,2)==ME1_VFS_RANGE);
    CHECK(me1_vfs_normalize(0,key,sizeof key)==ME1_VFS_INVALID);
    CHECK(me1_vfs_normalize("a",0,sizeof key)==ME1_VFS_INVALID);
    memset(too_long,'a',sizeof too_long-1); too_long[sizeof too_long-1]=0;
    CHECK(me1_vfs_normalize(too_long,key,sizeof key)==ME1_VFS_RANGE);
    return 0;
}
static int io_tests(const char *root) {
    Me1Vfs vfs; Me1VfsFile file={0};
    const Me1VfsEntry *entry=0;
    uint64_t size,at; size_t n; unsigned char buf[64];
    CHECK(me1_vfs_init(&vfs,root,me1_asset_catalog,me1_asset_catalog_count)==0);
    CHECK(me1_vfs_lookup(&vfs,"/app0/BIOGAME/COOKEDORBIS/MIXED.XXX",&entry)==0);
    CHECK(!strcmp(entry->path,"BioGame/CookedOrbis/Mixed.xxx"));
    CHECK(me1_vfs_stat(&vfs,"/app0/biogame/cookedorbis/mixed.xxx",&size)==0 && size==16);
    CHECK(me1_vfs_stat(&vfs,"/app0/absent",&size)==ME1_VFS_NOT_FOUND && size==0);
    CHECK(me1_vfs_open(&vfs,"/app0/biogame/cookedorbis/mixed.xxx",&file)==0);
    CHECK(me1_vfs_open(&vfs,"empty.dat",&file)==ME1_VFS_INVALID);
    CHECK(me1_vfs_read(&file,buf,5,&n)==0 && n==5 && !memcmp(buf,"01234",5));
    CHECK(me1_vfs_tell(&file,&at)==0 && at==5);
    CHECK(me1_vfs_seek(&file,-2,ME1_VFS_CUR)==0);
    CHECK(me1_vfs_read(&file,buf,3,&n)==0 && n==3 && !memcmp(buf,"345",3));
    CHECK(me1_vfs_seek(&file,-4,ME1_VFS_END)==0);
    CHECK(me1_vfs_read(&file,buf,sizeof buf,&n)==0 && n==4 && !memcmp(buf,"cdef",4));
    CHECK(me1_vfs_read(&file,buf,sizeof buf,&n)==0 && n==0);
    CHECK(me1_vfs_seek(&file,INT64_MIN,ME1_VFS_CUR)==ME1_VFS_RANGE);
    /* Seek past 2 GiB on a tiny READ-ONLY file: no disk allocation. */
    CHECK(me1_vfs_seek(&file,INT64_C(0x80000017),ME1_VFS_SET)==0);
    CHECK(me1_vfs_tell(&file,&at)==0 && at==UINT64_C(0x80000017));
    CHECK(me1_vfs_read(&file,buf,1,&n)==0 && n==0);
    CHECK(me1_vfs_seek(&file,INT64_MAX,ME1_VFS_CUR)==ME1_VFS_RANGE);
    CHECK(me1_vfs_seek(&file,0,ME1_VFS_SET)==0);
    CHECK(me1_vfs_read(&file,0,0,&n)==0 && n==0);
    CHECK(me1_vfs_read(&file,0,1,&n)==ME1_VFS_INVALID);
    CHECK(me1_vfs_close(&file)==0 && !file.stream);
    CHECK(me1_vfs_close(&file)==ME1_VFS_INVALID);
    CHECK(me1_vfs_open(&vfs,"/app0/empty.dat",&file)==0 && file.size==0);
    CHECK(me1_vfs_read(&file,buf,sizeof buf,&n)==0 && n==0);
    CHECK(me1_vfs_close(&file)==0);
    CHECK(me1_vfs_open(&vfs,"/app0/../secret",&file)==ME1_VFS_INVALID);
    return 0;
}
static int stale_test(const char *root) {
    Me1Vfs vfs; Me1VfsFile file={0};
    CHECK(me1_vfs_init(&vfs,root,me1_asset_catalog,me1_asset_catalog_count)==0);
    CHECK(me1_vfs_open(&vfs,"BioGame/CookedOrbis/Mixed.xxx",&file)==ME1_VFS_STALE);
    CHECK(!file.stream);
    return 0;
}
static int catalog_tests(const char *root) {
    Me1Vfs vfs; const Me1VfsEntry *out;
    const Me1VfsEntry duplicate[]={{"a","A",1},{"a","a",2}};
    const Me1VfsEntry escape[]={{"b","a/../b",1}};
    const Me1VfsEntry bad_key[]={{"UPPER","upper",1}};
    CHECK(me1_vfs_init(&vfs,root,duplicate,2)==ME1_VFS_INVALID);
    CHECK(me1_vfs_init(&vfs,root,escape,1)==ME1_VFS_INVALID);
    CHECK(me1_vfs_init(&vfs,root,bad_key,1)==ME1_VFS_INVALID);
    CHECK(me1_vfs_init(&vfs,root,0,0)==0);
    CHECK(me1_vfs_lookup(&vfs,"anything",&out)==ME1_VFS_NOT_FOUND);
    CHECK(me1_vfs_init(&vfs,"",0,0)==ME1_VFS_INVALID);
    CHECK(me1_vfs_lookup(&vfs,"anything",&out)==ME1_VFS_INVALID);
    return 0;
}
int main(int argc,char **argv) {
    if(argc!=3) return 2;
    if(!strcmp(argv[2],"normalize")) return normalize_tests();
    if(!strcmp(argv[2],"io")) return io_tests(argv[1]);
    if(!strcmp(argv[2],"stale")) return stale_test(argv[1]);
    if(!strcmp(argv[2],"catalog")) return catalog_tests(argv[1]);
    return 2;
}
'''


class IndexTests(unittest.TestCase):
    def test_index_is_deterministic_and_preserves_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); root=base/"game"; root.mkdir()
            (root/"Mixed.txt").write_bytes(b"abc")
            one=ai.build(root,base/"one"); two=ai.build(root,base/"two")
            self.assertEqual(one,two)
            self.assertEqual(one["files"],[dict(key="mixed.txt",path="Mixed.txt",size=3)])
            self.assertNotIn(str(root),json.dumps(one))

    def test_refuses_output_in_game_root_or_existing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for out in (root,root/"inside"):
                with self.assertRaisesRegex(ValueError,"outside"):
                    ai.build(root,out)
            empty=root/"game"; empty.mkdir()
            with self.assertRaisesRegex(ValueError,"already exists"):
                ai.build(empty,root)

    def test_rejects_case_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"Mixed.txt").write_bytes(b"x"); (root/"mixed.txt").write_bytes(b"y")
            with patch.object(ai.os,"walk",return_value=[(str(root),[],["Mixed.txt","mixed.txt"])]):
                with self.assertRaisesRegex(ValueError,"collision"):
                    ai.collect(root)

    def test_rejects_non_ascii_asset_names(self):
        for filename in ("café.txt", "bad\x7f.txt"):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); (root/filename).write_bytes(b"x")
                with self.assertRaisesRegex(ValueError,"unsupported asset path"):
                    ai.collect(root)

    def test_scan_errors_are_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(ai.os,"walk",side_effect=PermissionError("fixture denied")):
                with self.assertRaises(PermissionError): ai.collect(Path(tmp))


class VfsCTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler=shutil.which("clang")
        candidate=Path("C:/Program Files/LLVM/bin/clang.exe")
        compiler=compiler or (str(candidate) if candidate.exists() else None)
        if not compiler: raise unittest.SkipTest("clang is needed for portable VFS tests")
        cls.temp=tempfile.TemporaryDirectory(); base=Path(cls.temp.name)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root=base/"game"; cls.root.mkdir()
        (cls.root/"BioGame/CookedOrbis").mkdir(parents=True)
        (cls.root/"BioGame/Config").mkdir()
        cls.asset=cls.root/"BioGame/CookedOrbis/Mixed.xxx"
        cls.asset.write_bytes(b"0123456789abcdef")
        (cls.root/"BioGame/Config/Test.ini").write_bytes(b"hello\n")
        (cls.root/"empty.dat").write_bytes(b"")
        cls.out=base/"catalog"; ai.build(cls.root,cls.out)
        (base/"harness.c").write_text(HARNESS)
        vfs=Path(__file__).resolve().parents[1]/"runtime/vfs"
        cls.exe=base/("vfs_test.exe" if sys.platform=="win32" else "vfs_test")
        build=subprocess.run([compiler,"-std=c11","-Wall","-Wextra","-Werror","-pedantic","-D_CRT_SECURE_NO_WARNINGS",
                              "-I",str(vfs),"-I",str(cls.out),str(vfs/"me1_vfs.c"),str(cls.out/"asset_index.c"),str(base/"harness.c"),"-o",str(cls.exe)],capture_output=True,text=True)
        if build.returncode: raise RuntimeError(build.stdout+build.stderr)

    def run_case(self,mode):
        result=subprocess.run([str(self.exe),str(self.root),mode],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_path_normalization_and_mount_boundaries(self): self.run_case("normalize")
    def test_reads_eof_and_64_bit_seek(self): self.run_case("io")
    def test_catalog_validation(self): self.run_case("catalog")
    def test_rejects_stale_file_size(self):
        self.asset.write_bytes(b"0123456789abcdef!")
        try: self.run_case("stale")
        finally: self.asset.write_bytes(b"0123456789abcdef")


if __name__ == "__main__": unittest.main()
