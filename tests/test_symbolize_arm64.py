import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('symbolizer',Path(__file__).resolve().parents[1]/'tools/symbolize_arm64.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
SOURCE='''
.text
.globl _fn_0x100
_fn_0x100:
L_fn_0x100_loc_0x100:
    nop
L_fn_0x100_loc_0x105:
    nop
    ret
.globl host_helper
host_helper:
    ret
.globl _fn_0x200
_fn_0x200:
L_fn_0x200_loc_0x200:
    nop
    ret
'''
class Tests(unittest.TestCase):
    def test_known_addresses(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'input.S').write_text(SOURCE)
            clang=shutil.which('clang')
            if not clang and shutil.which('aarch64-linux-gnu-as'):
                subprocess.run(['aarch64-linux-gnu-as',str(p/'input.S'),'-o',str(p/'input.o')],check=True,capture_output=True)
                subprocess.run(['aarch64-linux-gnu-ld','-Ttext=0x40000000','-e','_fn_0x100',str(p/'input.o'),'-o',str(p/'input.elf')],check=True,capture_output=True)
            else:
                clang=clang or 'C:/Program Files/LLVM/bin/clang.exe'
                subprocess.run([clang,'--target=aarch64-none-elf','-nostdlib','-fuse-ld=lld','-Wl,-Ttext=0x40000000','-Wl,-e,_fn_0x100',str(p/'input.S'),'-o',str(p/'input.elf')],check=True,capture_output=True)
            r=m.symbolize(p/'input.elf',[0x40000000,0x40000008,0x4000000c,0x40000010,0x3fffffff,0x80000000])['addresses']
            self.assertEqual(r[0]['guest_block'],'0x100')
            self.assertEqual(r[1]['guest_block'],'0x105')
            self.assertEqual(r[1]['host_block_offset'],'0x4')
            self.assertEqual(r[2]['status'],'unmapped') # host helper is not a guest function
            self.assertEqual(r[3]['guest_function'],'0x200')
            self.assertEqual(r[4]['status'],'unmapped')
            self.assertEqual(r[5]['status'],'unmapped')
    def test_malformed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.elf'
            for data in (b'',b'\0'*64,b'\x7fELF\x02\x01'+b'\0'*58):
                p.write_bytes(data)
                with self.assertRaises(ValueError):m.symbolize(p,[1])
    def test_esr(self):
        r=m.decode_esr(0x96000061)
        self.assertEqual(r['kind'],'data abort')
        self.assertEqual(r['fault'],'alignment')
        self.assertTrue(r['write']);self.assertTrue(r['far_valid'])
        self.assertFalse(m.decode_esr(0x96000461)['far_valid'])
        self.assertEqual(m.decode_esr(0x86000004)['kind'],'instruction abort')
if __name__=='__main__':unittest.main()
