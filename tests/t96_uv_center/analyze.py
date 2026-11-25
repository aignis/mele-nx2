from pathlib import Path
import json,struct,hashlib,sys
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
bank=Path('/home/icasula/e3-t96-isolated');base=bank/'baseline';merged={}
for root in [bank,Path('/home/icasula/e3-t96-isolated-neighbors'),Path('/home/icasula/e3-t96-isolated-selected'),Path('/home/icasula/e3-t96-isolated-center')]:
 for r in json.loads((root/'probes.json').read_text()):merged[r['label']]=r
rows=[];buf=(base/'d13-input1-59fe31c0.bin').read_bytes()
for ch,name in enumerate(['V','U']):
 def sample(label):return merged[label]['samples']['303'][ch]
 assert sample('sanity')==0x12345678
 ix=sample('entry_index');neighbors=[]
 assert sample('metadata')==0xffffe000 and sample('low13')==sample('prediction')==0
 assert sample('center_weighted')==4 and sample('center_shifted')==sample('center_clamped')==0
 for i in range(8):
  n=sample('index'+str(i));v=sample('raw'+str(i));word=struct.unpack_from('<H',buf,2*n)[0];assert word==v&65535
  selected=sample('selected'+str(i));assert selected==0
  neighbors.append(dict(index_u16=n,guest=hex(0x59fe31c0+2*n),raw_u16=word,low13=word&8191,selected_low13=selected))
 rows.append(dict(output_channel=name,texture_channel=ch,producer_lane=sample('lane'),metadata_index_u16=ix,metadata_guest=hex(0x59fe31c0+2*ix),LDS_metadata_index_u32=sample('lds_meta_index'),raw_u16=65535&sample('metadata'),low13=sample('low13'),center_weighted=sample('center_weighted'),center_shifted=sample('center_shifted'),center_clamped=sample('center_clamped'),neighbors=neighbors))
# Baseline control302 is skipped by d13 and unchanged over the full16x16 chroma block.
a=(base/'d10-image1-59d81800.bin').read_bytes();b=(base/'d13-image0-59d81800.bin').read_bytes()
assert all(a[(y*1440+512)*2:(y*1440+528)*2]==b[(y*1440+512)*2:(y*1440+528)*2] for y in range(48,64))
for root in [bank,Path('/home/icasula/e3-t96-isolated-neighbors'),Path('/home/icasula/e3-t96-isolated-selected'),Path('/home/icasula/e3-t96-isolated-center')]:
 for r in json.loads((root/'probes.json').read_text()):
  rd=root/r['label'];assert (rd/'d10-image1-59d81800.bin').read_bytes()==a
  image=(rd/'d13-image0-59d81800.bin').read_bytes();assert all(image[(y*1440+512)*2:(y*1440+528)*2]==b[(y*1440+512)*2:(y*1440+528)*2] for y in range(48,64))
control=dict(center_chroma=[520,56],V=a[(56*1440+520)*2],U=a[(56*1440+520)*2+1],whole_16x16_unchanged=True)
# Retained T88 identifies the stage transition; it has a separate visual-drift caveat.
stages=[]
for f,addr in [('d10-input1-59fe31c0.bin',0x59fe31c0),('d10-postinput1-59fe31c0.bin',0x59fe31c0),('d11-input1-59fbf400.bin',0x59fbf400),('d11-postinput1-59fbf400.bin',0x59fbf400),('d13-input1-59fe31c0.bin',0x59fe31c0)]:
 payload=(Path('/home/icasula/e3-t88-bank/baseline')/f).read_bytes();stages.append(dict(snapshot=f,selected_u16=struct.unpack_from('<H',payload,0x59fecaa8-addr)[0]))
result=dict(schema=1,baseline=json.loads((bank/'baseline.json').read_text()),center303=rows,control302=control,minus5=dict(guest='0x59fecaa8',initial_u16=65531,signed_low13=-5,retained_T88_stages=stages,T77_pred13_u16=struct.unpack_from('<H',buf,0x59fecaa8-0x59fe31c0)[0],note='Retained T88 has readback drift; exact current center dependency uses original-preserving T96 input and gated probes.'),probe_count=len(merged),all_probe_previous_d10_and_control302_unchanged=True)
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
