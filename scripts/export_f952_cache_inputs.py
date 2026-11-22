"""Extract bounded code + BinaryInfo from the authoritative frozen request, without gap bytes."""
from pathlib import Path
import argparse,hashlib,json,struct
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=Path(__file__).resolve().parents[1];o=a.out.resolve();assert r/'out' in o.parents;o.mkdir(parents=True,exist_ok=True)
request=Path('V:/masseffect/me1-sw2/out/f32-frontier-final/seq96-request-0.me1req');data=request.read_bytes();assert hashlib.sha256(data).hexdigest()=='7a9bca98b2e096dc4a65fd576d7d2e1c08f04ac0b00156344ba894825d10e60a';pos=0
for _ in range(4):n=struct.unpack_from('<I',data,pos)[0];pos+=4+n
hw,sw,profile,n=struct.unpack_from('<IIII',data,pos);pos+=16+n*4;count=struct.unpack_from('<I',data,pos)[0];pos+=4;reads={}
for _ in range(count):
 address,n,ok=struct.unpack_from('<QII',data,pos);pos+=16
 if ok:reads[address,n]=data[pos:pos+n];pos+=n
assert pos==len(data)
address=0x4b803f00;code=reads[address,64];head=reads[address,8];assert code[:8]==head and struct.unpack_from('<I',code)[0]==0xbeeb03ff
meta_address=address+(struct.unpack_from('<I',code,4)[0]+1)*8;meta=reads[meta_address,32];assert meta[:7]==b'OrbShdr' and struct.unpack_from('<I',meta,8)[0]>>8==64
blob=b'E3CP0001'+struct.pack('<QQII',address,meta_address,len(code),len(meta))+code+meta
program=o/'ME1-CACHE-F952-program.bin';program.write_bytes(blob)
record=dict(request=str(request),request_sha256=hashlib.sha256(data).hexdigest(),code_guest=address,metadata_guest=meta_address,code_bytes=64,metadata_bytes=32,program_hash=hex(struct.unpack_from('<Q',meta,16)[0]),code_sha256=hashlib.sha256(code).hexdigest(),metadata_sha256=hashlib.sha256(meta).hexdigest(),path=str(program),sha256=hashlib.sha256(blob).hexdigest(),bytes=len(blob),gap_bytes_included=False)
(o/'program-provenance.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
