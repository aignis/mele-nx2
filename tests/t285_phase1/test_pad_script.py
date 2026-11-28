import unittest
from pad_script import validate_pad_script,pad_evidence
class PadScript(unittest.TestCase):
    def test_existing_sequence(self):validate_pad_script('20-21:0x8+60-61:0x4000+100-101:0x4000')
    def test_invalid(self):
        for spec in ['a','20-10:0x8','0-1:0x100000000','0-1:8+garbage']:
            with self.assertRaises(ValueError):validate_pad_script(spec)
    def test_guest_evidence(self):
        evidence=pad_evidence('PAD_SCRIPT first_read\nPAD_SCRIPT t=20.01 mask=0x8 reads=45\nPAD_SCRIPT t=21.02 mask=0x0 reads=50','20-21:0x8')
        self.assertTrue(evidence['first_guest_read']);self.assertEqual(evidence['nonzero_guest_events'],1)
    def test_unobserved_is_not_input(self):
        self.assertFalse(pad_evidence('ME1_PAD_SCRIPT=0-1:0x8','0-1:0x8')['first_guest_read'])
if __name__=='__main__':unittest.main()
