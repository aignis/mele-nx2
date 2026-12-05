"""Independent final-delivery identity and executable segment/tail check, four variants."""
import argparse,json,struct
from pathlib import Path
from compare import sha
from elf import read
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'));a=p.parse_args();R=a.repo;batch=R/'out/t3696/receipt.json';b=json.loads(batch.read_text());rows={}
for name,item in b['variants'].items():
 c=R/'out/t3696'/name.replace('-','/');m=c/'review-isa-inputs.json';assert sha(m)==item['review_sha256'];e=json.loads(m.read_text());assert sha(e['nro'])==e['sha256']==item['delivery']['sha256'];assert sha(e['elf'])==e['elf_sha256']==item['delivery']['final_elf_sha256']
 data,sections,_,ph=read(Path(e['elf']));nro=Path(e['nro']).read_bytes();off,size=struct.unpack_from('<II',nro,32);segments=[p for p in ph if p[0]==1 and p[1]&1];assert len(segments)==1;seg=segments[0];assert off==0 and seg[3]==0 and seg[5]<=size;assert nro[128:seg[5]]==data[seg[2]+128:seg[2]+seg[5]];tail=nro[seg[5]:size];assert not any(tail),'nonzero executable NRO tail padding'
 ex=sorted((s[3],s[3]+s[5]) for s in sections.values() if s[2]&4 and s[5]);cursor=0
 for begin,end in ex:assert begin==cursor;cursor=end
 assert cursor==seg[5],('unsectioned executable segment bytes',cursor,seg[5])
 rows[name]=dict(nro_sha256=e['sha256'],elf_sha256=e['elf_sha256'],elf_nro_identical_from_byte=128,elf_nro_identical_bytes=seg[5]-128,executable_section_bytes=cursor,executable_nro_tail_zero_bytes=len(tail),sealed_manifest_sha256=sha(m))
out=R/'out/t3697/delivery-check.json';out.write_text(json.dumps(dict(status='PASS_IDENTITY_AND_EXECUTABLE_MAPPING_ALL_FOUR',source_batch_sha256=sha(batch),variants=rows),indent=2)+'\n');print('PASS four exact NRO/ELF identities, contiguous executable sections and zero NRO tail')
