import importlib.util
from pathlib import Path
import unittest

root = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("t419", root / "scripts/t419_eop_overlay.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class EopOverlayTest(unittest.TestCase):
    def test_only_switch_and_order(self):
        body = "ProcessDownloadImages();\n#if defined(ME1_HOST_IMPORT_BUFFERS) && ME1_HOST_IMPORT_BUFFERS\n                if (rasterizer) rasterizer->Finish();\n#endif\n                event_eop->SignalFence(\n ProcessDownloadImages();\n release_mem->SignalFence("
        source = "#ifdef __SWITCH__\n" + body + "\n#else\n" + body + "\n#endif\n"
        result = m.transform(source)
        switch, other = result.split("\n#else\n", 1)
        self.assertEqual(other, body + "\n#endif\n")
        self.assertEqual(switch.count("rasterizer->Finish();"), 2)
        for call in ("event_eop->SignalFence(", "release_mem->SignalFence("):
            start = switch.rfind("ProcessDownloadImages();", 0, switch.index(call))
            self.assertIn("t419_eop_finishes.fetch_add", switch[start:switch.index(call)])
            self.assertIn("rasterizer->Finish();", switch[start:switch.index(call)])

if __name__ == "__main__": unittest.main()
