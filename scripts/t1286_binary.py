from pathlib import Path
import json,hashlib,struct,subprocess,tempfile,sys

def verify(elf,nro,out):
 out=Path(out);out.mkdir(exist_ok=True);e=Path(elf).read_bytes();b=Path(nro).read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest()
 assert e[:6]==b'\x7fELF\x02\x01' and b[16:20]==b'NRO0'
 size=struct.unpack_from('<I',b,24)[0];assert b[size:size+4]==b'ASET';asset=struct.unpack_from('<II6Q',b,size);assert asset[:2]==(0x54455341,0);assert asset[3]==asset[7]==0
 nacp=b[size+asset[4]:size+asset[4]+asset[5]];assert len(nacp)==16384
 tool='/opt/devkitpro/tools/bin/elf2nro'
 with tempfile.TemporaryDirectory(prefix='t1214-binary-') as temp:
  t=Path(temp);(t/'asset.nacp').write_bytes(nacp)
  c=[tool,str(elf),str(t/'converted.nro'),'--nacp='+str(t/'asset.nacp')];r=subprocess.run(c,capture_output=True,text=True);(out/'conversion.log').write_text(r.stdout+r.stderr);assert r.returncode==0
  assert (t/'converted.nro').read_bytes()==b,'Full ELF to NRO conversion mismatch'
 phoff=struct.unpack_from('<Q',e,32)[0];phsize,n=struct.unpack_from('<HH',e,54);loads=[struct.unpack_from('<II6Q',e,phoff+i*phsize) for i in range(n)];loads=[x for x in loads if x[0]==1];assert len(loads)==3;segs=[]
 for i,(_,flags,offset,va,pa,fs,ms,align) in enumerate(loads):
  no,ns=struct.unpack_from('<II',b,32+i*8);assert no==va and ns==((fs+4095)&~4095)
  a=e[offset:offset+fs];v=b[no:no+fs]
  if i==0:assert a[16:128]==bytes(112) and a[:16]==v[:16] and a[128:]==v[128:]
  else:assert a==v
  assert b[no+fs:no+ns]==bytes(ns-fs)
  segs.append(dict(index=i,flags=flags,elf_offset=offset,virtual_address=va,file_bytes=fs,memory_bytes=ms,nro_offset=no,nro_bytes=ns,padding_bytes=ns-fs,payload_equal=True))
 receipt=dict(status='PASS',elf_sha256=sha(e),nro_sha256=sha(b),entire_conversion_equal=True,converter_sha256=sha(Path(tool).read_bytes()),segments=segs,nacp_sha256=sha(nacp),header_transform='elf2nro overwrites reserved 0x10..0x7f; full exact converter comparison includes these bytes',difference_outside_transform=0)
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt
if __name__=='__main__':verify(*sys.argv[1:])
