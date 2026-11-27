import importlib.util,json,hashlib,tempfile,unittest
from pathlib import Path
from resources import validate_resources,sha256

class Resources(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.data={'backend':'vulkan','vc_mock':False,'host_root':'assets/','sha256':{}}
        for key in ['binary','guest_image','filelist','link_map']:
            p=self.root/key;p.write_bytes(b'vulkan.o' if key=='link_map' else b'x')
            self.data[key]=key
        elf=bytearray(20);elf[:5]=b'\x7fELF\x02';elf[18:20]=b'\xb7\x00';(self.root/'binary').write_bytes(elf)
        for key in ['binary','guest_image','filelist','link_map']:self.data['sha256'][key]=sha256(self.root/key)
        icd=self.root/'sysroot/usr/share/vulkan/icd.d';icd.mkdir(parents=True);(icd/'lvp.json').write_text('{}')
        self.data['sysroot']='sysroot';self.receipt=self.root/'resources.json'
    def tearDown(self):self.tmp.cleanup()
    def check(self):
        self.receipt.write_text(json.dumps(self.data));return validate_resources(self.receipt)
    def test_receipt(self):self.assertEqual(self.check()['binary'],self.root/'binary')
    def test_mock_flag(self):
        self.data['vc_mock']=True
        with self.assertRaisesRegex(ValueError,'VC_MOCK'):self.check()
    def test_mock_object(self):
        (self.root/'link_map').write_text('vulkan.o lift_vc_mock.o');self.data['sha256']['link_map']=sha256(self.root/'link_map')
        with self.assertRaisesRegex(ValueError,'no mock'):self.check()
    def test_changed_binary(self):
        (self.root/'binary').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):self.check()
    def test_wrong_game_binding(self):
        self.data['host_root']='/old/game/'
        with self.assertRaisesRegex(ValueError,'HOST_ROOT'):self.check()
    def test_missing_resource(self):
        (self.root/'guest_image').unlink()
        with self.assertRaisesRegex(ValueError,'missing resource'):self.check()
    def test_wrong_architecture(self):
        (self.root/'binary').write_bytes(b'x'*20);self.data['sha256']['binary']=sha256(self.root/'binary')
        with self.assertRaisesRegex(ValueError,'AArch64'):self.check()
if __name__=='__main__':unittest.main()
