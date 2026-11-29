"""First native83 compute producer; raw code from T171 corpus, witnessed state from83 meta."""
from pathlib import Path
import argparse,hashlib,json,mmap,os,struct,subprocess
from preflight import BUILD,IDENTITY,ROOT

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--producer',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--program',type=lambda s:int(s,0),required=True);p.add_argument('--meta',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 corpus=json.loads(a.manifest.read_text());capture=Path(corpus['capture']);assert capture.stat().st_size==corpus['bytes'] and sha(capture)==corpus['sha256']
 matches=[];program=a.program
 with capture.open('rb') as f:
  with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
   pos=0
   while True:
    pos=data.find(b'OrbShdr',pos)
    if pos<0:break
    if struct.unpack_from('<Q',data,pos+16)[0]==program:
     length=struct.unpack_from('<I',data,pos+8)[0]>>8
     assert length>0 and length%4==0
     for rg in corpus['ranges']:
      if not rg['file_offset']<=pos<rg['file_offset']+rg['size']:continue
      q=data.find(bytes.fromhex('ff03ebbe'),max(rg['file_offset'],pos-0x10000),pos)
      while q>=0:
       if (q-rg['file_offset'])%4==0 and q+(struct.unpack_from('<I',data,q+4)[0]+1)*8==pos:
        assert q+length<=rg['file_offset']+rg['size']
        code=data[q:q+length];digest=hashlib.sha256(code).hexdigest();matches.append(dict(file_offset=q,header_offset=pos,guest=rg['guest']+q-rg['file_offset'],bytes=length,sha256=digest));(a.out/'guest-code.bin').write_bytes(code)
       q=data.find(bytes.fromhex('ff03ebbe'),q+4,pos)
    pos+=7
 assert matches and len({m['sha256'] for m in matches})==1,'ambiguous guest shader code'

 inputs=[a.source/'profile.bin',a.source/'closed-gfx'/a.meta]
 (a.out/'ranges.txt').write_text(''.join(f"{x['guest']} {x['size']} {x['file_offset']}\n" for x in corpus['ranges']))
 userdata=a.out/'userdata';userdata.mkdir()
 (a.out/'inputs.json').write_text(json.dumps(dict(code_matches=matches,corpus_sha256=corpus['sha256'],inputs=[dict(file=str(p),sha256=sha(p)) for p in inputs]),indent=2))
 with (a.out/'produce.log').open('w') as log:
  subprocess.run([str(a.producer),*[str(p) for p in inputs],str(a.out/'guest-code.bin'),str(a.out/'generation')],cwd=a.out,env=dict(os.environ,XDG_DATA_HOME=str(userdata),T985_CAPTURE=str(capture),T985_RANGES=str(a.out/'ranges.txt')),check=True,timeout=60,stdout=log,stderr=subprocess.STDOUT)
 print(a.out/'generation')
if __name__=='__main__':main()
