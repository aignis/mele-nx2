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
 p=argparse.ArgumentParser();p.add_argument('--producer',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 corpus=json.loads(a.manifest.read_text());capture=Path(corpus['capture']);assert capture.stat().st_size==corpus['bytes'] and sha(capture)==corpus['sha256']
 matches=[];program=0x55031cc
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
 assert matches[0]['sha256']=='ceb157c03027c62cf051299f33a0da0782b77ed95e3d5b9c25f709b65c3fbbe4'
 inputs=[a.source/'profile.bin',a.source/'closed-compute/0x00000055a4f90d19.meta',a.source/'closed-compute/c_0x00000055a4f90d19.key']
 userdata=a.out/'userdata';userdata.mkdir()
 with (a.out/'produce.log').open('w') as log:
  subprocess.run([str(a.producer),*[str(p) for p in inputs],str(a.out/'guest-code.bin'),str(a.out/'generation')],cwd=a.out,env=dict(os.environ,XDG_DATA_HOME=str(userdata)),check=True,timeout=60,stdout=log,stderr=subprocess.STDOUT)
 subprocess.run(['python3',str(ROOT/'scripts/t235_make_package.py'),str(a.out/'generation'),str(a.out/'package')],check=True)
 provenance=dict(reproducibility='NOT_CERTIFIED; separate repeated-run validation required',target_build=BUILD,target_nro_sha256='f5f3d945984b90492607f3429e7ba534bfb36e5d1ef6e75c807c9f3e5a215050',identity=IDENTITY,
 compiler=dict(sha256=sha(a.producer),mode='PC host, destination83 __SWITCH__ shader sources, portable SRT; zero renderer objects'),
 packager_sha256=sha(ROOT/'scripts/t235_make_package.py'),producer_source_sha256=sha(ROOT/'tests/t985/produce_compute.cpp'),
 inputs=[dict(file=str(p),sha256=sha(p)) for p in inputs],corpus=dict(manifest=str(a.manifest),manifest_sha256=sha(a.manifest),capture_sha256=corpus['sha256'],code_matches=matches),
 state='exact native83 runtime/bindings and direct SRT read witness from native478 metadata; no substitution of differing T171 resource state',
 coverage=dict(compute_variants=1,compute_keys=1,graphics_variants=0,graphics_keys=0,scope='only program0x55031cc permutation0 witnessed by supplied native83 state; no total corpus/game coverage claim',gpu_pipeline_preparation='PENDING_SWITCH',unknown_variant_fallback='consumer Select verified separately; GPU/runtime translation pending'),
 files=[dict(file=p.name,sha256=sha(p)) for p in sorted((a.out/'package').iterdir()) if p.name!='provenance.json'])
 (a.out/'package/provenance.json').write_text(json.dumps(provenance,indent=2)+chr(10));print(a.out/'package')
if __name__=='__main__':main()
