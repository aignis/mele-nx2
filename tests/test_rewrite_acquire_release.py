import unittest
from tools.rewrite_acquire_release import rewrite


class RewriteTest(unittest.TestCase):
    def test_order_width_comments_and_atomic_operations(self):
        src = ("    ldapr w17, [x7] // word\n    ldapr x2, [x3]\n"
               "    stlr w17, [x7]\n    stlr x4, [x5]\n"
               "    ldaprb w1, [x2]\n    stlrh w3, [x4]\n"
               "    ldaddal w0, w1, [x2]\n    swpal x0, x1, [x2]\n"
               "    caspal x0, x1, x2, x3, [x4]\n")
        got, counts = rewrite(src)
        self.assertIn("    ldr w17, [x7] // word\n    dmb ishld\n", got)
        self.assertIn("    dmb ish\n    str x4, [x5]\n", got)
        for unchanged in src.splitlines()[4:]:
            self.assertIn(unchanged + "\n", got)
        self.assertEqual(counts["ldapr_w"], 1)
        self.assertEqual(counts["stlr_x"], 1)
        self.assertEqual(counts["caspal"], 1)


if __name__ == "__main__":
    unittest.main()
