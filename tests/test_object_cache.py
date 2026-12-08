"""Unit tests for build/noncorpus/object_cache.py cross-build/worktree reuse."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build' / 'noncorpus'))
import object_cache as oc  # noqa: E402


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_signed_receipt(build_root: Path, compiler: Path, src_rel: str, hdr_rel: str, obj_rel: str, commit: str, extra_flags=()):
    src_bytes = (build_root / 'source' / src_rel).read_bytes()
    hdr_bytes = (build_root / 'source' / hdr_rel).read_bytes()
    obj_bytes = (build_root / obj_rel).read_bytes()
    tc_bytes = compiler.read_bytes()
    cmd = [
        str(compiler),
        '-O2',
        *extra_flags,
        f'-I{build_root}/source/include',
        '-MMD',
        '-MP',
        '-MF',
        f'{build_root}/objects/unit.d',
        '-c',
        f'{build_root}/source/{src_rel}',
        '-o',
        f'{build_root}/{obj_rel}',
    ]
    rec = {
        'schema_version': '2.0',
        'cwd': str(build_root),
        'toolchain': {
            'compiler_path': str(compiler),
            'compiler_realpath': str(compiler),
            'compiler_sha256': _sha_bytes(tc_bytes),
        },
        'command': cmd,
        'compile_returncode': 0,
        'sources': [
            {
                'origin': 'git',
                'commit': commit,
                'git_path': src_rel,
                'git_blob_sha256': _sha_bytes(src_bytes),
                'local_path': str(build_root / 'source' / src_rel),
                'sha256_before': _sha_bytes(src_bytes),
                'sha256_after': _sha_bytes(src_bytes),
            }
        ],
        'headers': [
            {
                'origin': 'git',
                'commit': commit,
                'git_path': hdr_rel,
                'git_blob_sha256': _sha_bytes(hdr_bytes),
                'local_path': str(build_root / 'source' / hdr_rel),
                'sha256_before': _sha_bytes(hdr_bytes),
                'sha256_after': _sha_bytes(hdr_bytes),
            }
        ],
        'transformations': [],
        'object': {
            'path': str(build_root / obj_rel),
            'sha256': _sha_bytes(obj_bytes),
        },
    }
    rec['receipt_digest_sha256'] = oc.compute_receipt_digest(rec)
    return rec


class ObjectCacheTests(unittest.TestCase):
    def test_normalize_command_avoids_prefix_collision(self):
        cmd1 = ['g++', '-I/tmp/b/t3993/source', '-Wa,-I/tmp/b/t3993/aux', '-o', '/tmp/b/t3993/objects/a.o']
        cmd2 = ['g++', '-I/tmp/b/t3993-2/source', '-Wa,-I/tmp/b/t3993-2/aux', '-o', '/tmp/b/t3993-2/objects/a.o']
        self.assertEqual(oc.normalize_command(cmd1, '/tmp/b/t3993'), oc.normalize_command(cmd2, '/tmp/b/t3993-2'))
        self.assertNotEqual(oc.normalize_command(cmd2, '/tmp/b/t3993'), oc.normalize_command(cmd1, '/tmp/b/t3993'))

    def test_cross_build_reuse_and_invalidation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            compiler = root / 'fake-g++'
            compiler.write_bytes(b'compiler-v1')

            b1 = root / 'build-wt1'
            b2 = root / 'build-wt2'
            cache_dir = root / '.object-cache'
            for b in (b1, b2):
                (b / 'source' / 'glslang').mkdir(parents=True)
                (b / 'source' / 'include').mkdir(parents=True)
                (b / 'objects').mkdir(parents=True)
                (b / 'source' / 'glslang' / 'glslang_tab.cpp').write_bytes(b'int parser() { return 1; }\n')
                (b / 'source' / 'include' / 'hdr.h').write_bytes(b'#define V 1\n')

            obj1 = b1 / 'objects' / 'glslang.o'
            obj1.write_bytes(b'ELF-OBJECT-DATA')
            rec1 = _make_signed_receipt(b1, compiler, 'glslang/glslang_tab.cpp', 'include/hdr.h', 'objects/glslang.o', 'commitA')
            rec1_path = b1 / 'objects' / 'glslang.receipt.json'
            rec1_path.write_text(json.dumps(rec1))

            # Expected command in b2 (different build root and different commit).
            cmd2 = [
                str(compiler), '-O2', f'-I{b2}/source/include', '-MMD', '-MP', '-MF', f'{b2}/objects/unit.d',
                '-c', f'{b2}/source/glslang/glslang_tab.cpp', '-o', f'{b2}/objects/glslang.o',
            ]
            src_sha = _sha_bytes((b2 / 'source' / 'glslang' / 'glslang_tab.cpp').read_bytes())
            tc_sha = _sha_bytes(compiler.read_bytes())
            bucket = oc.cache_bucket('glslang/glslang_tab.cpp', oc.normalize_command(cmd2, b2), src_sha, tc_sha)

            self.assertTrue(oc.store_cached_object(cache_dir, bucket, obj1, rec1_path, rec1))

            # Restore into completely fresh b2 without touching b1.
            obj2 = b2 / 'objects' / 'glslang.o'
            rec2_path = b2 / 'objects' / 'glslang.receipt.json'
            restored = oc.restore_cached_object(cache_dir, bucket, obj2, rec2_path, cmd2, b2, commit='commitB')
            self.assertIsNotNone(restored)
            self.assertEqual(obj2.read_bytes(), b'ELF-OBJECT-DATA')

            # Changing flags must miss.
            cmd2_diff_flag = [str(compiler), '-O3', *cmd2[2:]]
            self.assertFalse(oc.validate_receipt(restored, obj2, cmd2_diff_flag, b2, commit='commitB'))

            # Changing header content in b2 must miss.
            (b2 / 'source' / 'include' / 'hdr.h').write_bytes(b'#define V 2\n')
            self.assertFalse(oc.validate_receipt(restored, obj2, cmd2, b2, commit='commitB'))


if __name__ == '__main__':
    unittest.main()
