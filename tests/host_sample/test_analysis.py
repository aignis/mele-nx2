import sys
from pathlib import Path
import subprocess
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
import analyze_host_sample as m

ASM = """
.text
.global _fn_0x100
.type _fn_0x100, %function
_fn_0x100:
 nop
L_fn_0x100_loc_0x105:
 nop
L_internal_barrier:
 ret
.size _fn_0x100, .-_fn_0x100
.global hle_sleep_named
.type hle_sleep_named, %function
hle_sleep_named:
 ret
.size hle_sleep_named, .-hle_sleep_named
.global host_helper
.type host_helper, %function
host_helper:
 ret
.size host_helper, .-host_helper
"""
class Analysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        (cls.d/"in.S").write_text(ASM)
        subprocess.run(["aarch64-linux-gnu-as",str(cls.d/"in.S"),"-o",str(cls.d/"in.o")],check=True)
        cls.elf = cls.d/"test.elf"
        subprocess.run(["aarch64-linux-gnu-ld","-Ttext=0x400000","-e","_fn_0x100",
                        str(cls.d/"in.o"),"-o",str(cls.elf)],check=True)
        cls.digest = m.sha256(cls.elf)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def run_log(self, text, bias=0, digest=None):
        log=self.d/"input.log"; log.write_text(text)
        return m.analyze(log,self.elf,digest or self.digest,435255,bias,
                         "synthetic link address plus test bias",{"hle_sleep_named"})
    def test_resolution_bias_interior_categories_and_wrong_tid(self):
        for bias in (0,0x100000000):
            lines=["T84_ROLE tid=435255 role=guest slot=-1"]
            for n,(tid,pc) in enumerate([(435255,0x400000),(435255,0x400004),
                         (435255,0x400008),(435255,0x40000c),(435255,0x400010),
                         (435255,0x900000),(435999,0x400000)]):
                lines.append(f"HOST_SAMPLE n={n} tid={tid} slot=-1 host_pc={hex(pc+bias)}")
            result=self.run_log("\n".join(lines),bias)
            self.assertEqual(result["accepted"],6)
            self.assertEqual(result["rejected"],{"other_tid":1})
            self.assertEqual(result["categories"],dict(guest=3,HLE=1,host=1,unknown=1))
            self.assertEqual(result["coverage"],5/6)
            self.assertEqual(result["functions"][0]["function"],"_fn_0x100")
            self.assertEqual(result["functions"][0]["samples"],3)
            self.assertNotIn("wait", result["records"][3])
    def test_historical_records_fail_closed(self):
        result=self.run_log((Path(__file__).parent/"historical.log").read_text())
        self.assertEqual(result["rejected"],{"missing_tid":3})
        self.assertEqual(result["accepted"],0)
        self.assertIsNone(result["coverage"])
    def test_bad_identity(self):
        with self.assertRaisesRegex(ValueError,"SHA256"):
            self.run_log("",digest="0"*64)
        with self.assertRaisesRegex(ValueError,"accredited"):
            self.run_log("T84_ROLE tid=99 role=guest slot=-1")
    def test_malformed_conflicting_slot_and_missing_pc(self):
        text="T84_ROLE tid=435255 role=guest slot=-1\n"
        text+="HOST_SAMPLE tid=435255 slot=2 host_pc=0x400000\n"
        text+="HOST_SAMPLE tid=435255 host_pc=0x400001\n"
        text+="HOST_SAMPLE tid=435255\n"
        r=self.run_log(text)
        self.assertEqual(r["rejected"],dict(conflicting_slot=1,malformed=2))
if __name__=="__main__": unittest.main()
