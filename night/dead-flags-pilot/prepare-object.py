from pathlib import Path
import sys,re,json,gzip,csv,hashlib,struct
from collections import Counter

O=Path(__file__).resolve().parent;B=O.parents[1];A=B/'127-cpu-jumptables/t1511'
sys.path.insert(0,'/home/icasula/e1-t1511-scan-exclusions/tools');from macho_asm_to_elf import convert_line
sys.path.insert(0,'/home/icasula/e2-t1214-profiler/tests/t1205');from transform import transform;from rewrite_flagm2 import rewrite
s=(O/'on-generated/code_000.s').read_text();s=s[s.index('.globl _fn_0x7b330\n'):].rstrip()+'\n\n';s='\n'.join(convert_line(l) for l in s.splitlines())+'\n';s=re.sub(r'\bL_(?!fn_)([A-Za-z0-9_]+)',r'L_t1511_\1',s);problems=[];s=rewrite(s,'_fn_0x7b330',Counter(),problems);assert not problems;s,counts=transform(s)
raw=(A/'code_008.s').read_text();old=(A/'function.profiled.s').read_text();assert raw.count(old)==1;new=raw.replace(old,s);off=raw.splitlines();on=new.splitlines();mapping={};i=j=changes=0
while i<len(off):
 if off[i]==on[j]:mapping[i]=j;i+=1;j+=1;continue
 assert off[i].strip()=='cset w2, cs' and off[i+2].strip()=='rmif x2, #63, #2' and off[i+1].replace('adds ','add ')==on[j],(i,off[i:i+4],on[j:j+4]);changes+=1;i+=3;j+=1
assert changes==14 and j==len(on)
data=Path('/tmp/me1-build/t1783/off-code_008.o').read_bytes();shoff=struct.unpack_from('<Q',data,40)[0];shsize,shnum,shstr=struct.unpack_from('<HHH',data,58);hdr=lambda n:struct.unpack_from('<IIQQQQIIQQ',data,shoff+n*shsize);strings=hdr(shstr);names=data[strings[4]:strings[4]+strings[5]];sectionoff=next(hdr(n)[4] for n in range(shnum) if names[hdr(n)[0]:].split(b'\0')[0]==b'.text')
listing={}
for line in (O/'off-listing.txt').read_text().splitlines():
 m=re.match(r'\s*(\d+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]{8})\s',line)
 if m:listing[int(m[2],16)+sectionoff]=int(m[1])-1
patches=[]
with gzip.open(B/'barriers133/stack/offsets.tsv.gz','rt') as f:
 for row in csv.DictReader(f,delimiter='\t'):
  if row['object']!='code_008.o':continue
  offset=int(row['file_offset_hex'],16);idx=listing[offset];assert off[idx].strip().startswith('dmb ');target=mapping[idx];assert on[target]==off[idx];on[target]='    nop // T1783 preserves N01 '+off[idx].strip();patches.append({'original_file_offset':offset,'off_source_line':idx+1,'on_source_line':target+1,'original':off[idx].strip()})
assert len(patches)==1193
(O/'code_008.s').write_text('\n'.join(on)+'\n');(O/'N01-preserved-patches.json').write_text(json.dumps({'status':'PASS_SOURCE_MAPPING','count':len(patches),'patches':patches},indent=2)+'\n');print('14 INC lowerings, 1193 N01 DMB patches, hooks/profile retained',counts)
