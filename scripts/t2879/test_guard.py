"""Real compiler/ar fixtures; run in WSL with native gcc/binutils."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from guard import scan, inspect, semantic, digest

class Native(unittest.TestCase):
    def test_native_archives_and_fallback(self):
        with tempfile.TemporaryDirectory(prefix='t2879-') as tmp:
            r=Path(tmp)
            def obj(name,source):
                p=r/(name+'.cpp');p.write_text(source);o=r/(name+'.o')
                subprocess.run(['g++','-O1','-fno-inline','-c',str(p),'-o',str(o)],check=True)
                return o
            arm=r/'arm.s';arm.write_text('.text\n.global legacy_arm64\nlegacy_arm64:\n mov x0, #17\n ret\n')
            armobj=r/'arm.o'
            subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c',str(arm),'-o',str(armobj)],check=True)
            armpolicy={'entries':scan(armobj)}
            with self.assertRaisesRegex(ValueError,'Old corpus'):inspect(armpolicy,[armobj],['legacy_arm64'])
            armmix=r/'armmix.a';subprocess.run(['ar','rcs',str(armmix),str(armobj)],check=True)
            with self.assertRaisesRegex(ValueError,'Old corpus'):inspect(armpolicy,[armmix],['legacy_arm64'])
            old=obj('old','extern "C" long old_guest(long x) { for(long i=0;i<37;i++) x=x*17+i; return x; }')
            good=obj('good','extern "C" long cpp_guest(long x) { return x+9; }')
            bridge=obj('bridge','extern "C" long legacy_bridge(long x) { return x*5; }')
            policy={'entries':scan(old)}; denied=['legacy_bridge','fallback_arm64']
            self.assertEqual(len(inspect(policy,[good],denied)),1)
            with self.assertRaisesRegex(ValueError,'Old corpus'):inspect(policy,[old],denied)
            with self.assertRaisesRegex(ValueError,'Fallback symbol'):inspect(policy,[bridge],denied)
            renamed=r/'renamed.o'
            subprocess.run(['objcopy','--redefine-sym','old_guest=innocent_cpp',str(old),str(renamed)],check=True)
            with self.assertRaisesRegex(ValueError,'machine code'):inspect(policy,[renamed],denied)
            archive=r/'mixed.a';subprocess.run(['ar','rcs',str(archive),str(good),str(renamed)],check=True)
            with self.assertRaisesRegex(ValueError,'machine code'):inspect(policy,[archive],denied)
            archive2=r/'bridge.a';subprocess.run(['ar','rcs',str(archive2),str(good),str(bridge)],check=True)
            with self.assertRaisesRegex(ValueError,'Fallback symbol'):inspect(policy,[archive2],denied)
            archive3=r/'pure.a';subprocess.run(['ar','rcs',str(archive3),str(good)],check=True)
            self.assertEqual(len(inspect(policy,[archive3],denied)),1)
            # Effective linker selection: archive contains bad bridge but doesn't extract it.
            main=obj('main','extern "C" long cpp_guest(long); int main(){ return cpp_guest(3); }')
            elf=r/'app';mp=r/'app.map'
            subprocess.run(['g++',str(main),str(archive2),'-Wl,-Map,'+str(mp),'-o',str(elf)],check=True)
            syms=subprocess.check_output(['nm',str(elf)],text=True)
            self.assertNotIn('legacy_bridge',syms)
            self.assertIn('good.o',mp.read_text())
            # Still rejected: absence from effective ELF is insufficient.
            with self.assertRaisesRegex(ValueError,'Fallback symbol'):inspect(policy,[archive2],denied)
            report=dict(policy='fail-explicit-no-arm64-fallback',fallback_count=0,delegated_count=0,
                        operations={'add':'cpp','bad':'explicit_failure'},targets={'0':'resolved','1':'explicit_failure'},
                        emitted_sha256={str(good):digest(good.read_bytes())},explicit_failure_handler='cpp_fail',runtime_witness_sha256='a'*64)
            semantic(report,[good],report['operations'],report['targets'])
            for field in ('fallback_count','delegated_count'):
                q=copy.deepcopy(report);q[field]=1
                with self.assertRaisesRegex(ValueError,'fallback/delegation'):semantic(q,[good],report['operations'],report['targets'])
            q=copy.deepcopy(report);q['targets']['1']='arm64'
            with self.assertRaises(ValueError):semantic(q,[good],q['operations'],q['targets'])
            print('PASS: native/archive positive; old object, renamed text, bridge, mixed archive, unselected member, semantic delegation negatives')
if __name__=='__main__':unittest.main()
