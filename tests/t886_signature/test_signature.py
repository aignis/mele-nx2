import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from submit_signature import signature, decode, Rejected

HERE = Path(__file__).parent

def packet(op, *body):
    return struct.pack('<%dI' % (len(body)+1), 0xc0000000 | ((len(body)-1)<<16) | (op<<8), *body)

def buf(data, address=0x1000, lane='DCB'):
    return dict(lane=lane, address=address, size=len(data), data=data)

def sig(data):
    return signature([[buf(data)]])['sha256']

class SignatureTests(unittest.TestCase):
    def test_capture_subset(self):
        data=(HERE/'captured_inline.pm4').read_bytes()
        result=signature([[buf(data)]])
        self.assertEqual(result['packets'],360)
        self.assertEqual(len(result['work']),19)
        self.assertEqual(result['sha256'],signature([[buf(data,0xfeed0000)]])['sha256'])
        # Every captured word is significant, including markers, register addresses,
        # payload addresses, flags and padding. A mutation may reject, never equal.
        for offset in range(0,len(data),4):
            changed=bytearray(data);changed[offset]^=1
            try: self.assertNotEqual(sig(bytes(changed)),result['sha256'])
            except Rejected: pass

    def test_work_and_order(self):
        draw=packet(0x2d,100,2);dispatch=packet(0x15,4,5,6,1)
        for changed in (packet(0x2d,101,2)+dispatch,
                        draw+packet(0x15,4,5,7,1),dispatch+draw):
            self.assertNotEqual(sig(draw+dispatch),sig(changed))
        self.assertNotEqual(signature([[buf(draw),buf(dispatch)]])['sha256'],
                            signature([[buf(dispatch),buf(draw)]])['sha256'])
        self.assertNotEqual(signature([[buf(draw),buf(dispatch)]])['sha256'],
                            signature([[buf(draw)],[buf(dispatch)]])['sha256'])
        self.assertNotEqual(sig(draw),signature([[buf(draw,lane='CCB')]])['sha256'])
        self.assertNotEqual(sig(draw),sig(draw+struct.pack('<I',0x80000000)))

    def test_internal_address_not_normalized(self):
        self.assertNotEqual(sig(packet(0x76,0x48,0x1000)),sig(packet(0x76,0x48,0x2000)))
        self.assertNotEqual(sig(packet(0x2f,1)),sig(packet(0x2f,2)))

    def test_rejects(self):
        for data in (b'x',struct.pack('<I',0),packet(0xff,0),packet(0x3f,0,0,1),
                     packet(0x15,1,2,3),packet(0x2d,1),packet(0x76,0),
                     packet(0x46,0x100),packet(0x16,0,0),packet(0x50,0,0,0,0,0),packet(0x2d,1,2)[:-4]):
            with self.assertRaises(Rejected):sig(data)
        with self.assertRaises(Rejected):signature([[dict(lane='DCB',size=4,data=b'')]])
        with self.assertRaises(Rejected):signature([[buf(b'',lane='other')]])

    def test_full_capture_if_available(self):
        metadata=json.loads((HERE/'fixture.json').read_text());source=Path(metadata['source'])
        if not source.exists():self.skipTest('original external capture unavailable')
        data=source.read_bytes();self.assertEqual(hashlib.sha256(data).hexdigest(),metadata['sha256'])
        self.assertEqual(signature([[buf(data)]])['submits'][0][0]['size'],len(data))

    def test_full_corpus(self):
        manifest=json.loads((HERE/'corpus.json').read_text())
        total=0
        for stream in manifest['streams']:
            data=(HERE/'corpus'/stream['file']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),stream['sha256'])
            result=signature([[buf(data),buf(b'',lane='CCB')]])
            self.assertEqual(result['packets'],stream['packets'])
            original=sig(data)
            self.assertEqual(original,signature([[buf(data,address=0xdeadbeef)]])['sha256'])
            with self.assertRaises(Rejected):sig(data+packet(0xff,0))
            with self.assertRaises(Rejected):sig(data+b'X')
            packets=result['submits'][0][0]['packets']
            self.assertEqual(sum(x['dwords']*4 for x in packets),len(data))
            total+=len(packets)
            # Exhaustive payload mutation includes work, sync, addresses and constants.
            for item in packets:
                for word in range(1,item['dwords']):
                    changed=bytearray(data);changed[item['offset']+word*4]^=1
                    try:self.assertNotEqual(sig(bytes(changed)),original)
                    except Rejected:pass
                # Valid framing with the wrong payload size must reject fixed forms.
                if item.get('opcode') in (0x27,0x3c,0x46,0x47,0x48,0x50,0x58):
                    raw=data[item['offset']:item['offset']+item['dwords']*4]
                    h=struct.unpack_from('<I',raw)[0]
                    changed=struct.pack('<I',h+(1<<16))+raw[4:]+bytes(4)
                    with self.assertRaises(Rejected):decode(changed)
        self.assertEqual(total,4603)

if __name__=='__main__':unittest.main()
