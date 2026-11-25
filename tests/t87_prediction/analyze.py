from pathlib import Path
import json,struct,hashlib,re,sys
bank=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
old=Path('/home/icasula/e3-t77-bank-20261125a/stages-001');t78=Path('/home/icasula/e3-t78-bank-20261125a/stages-001');repo=Path(__file__).resolve().parents[2]
manifest=json.loads(Path('/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json').read_text())
def cap(a,n):
 q=next(x for x in manifest['ranges'] if x['guest']<=a and a+n<=x['guest']+x['size'])
 with open(manifest['capture'],'rb') as f:f.seek(q['file_offset']+a-q['guest']);return f.read(n)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
probes=json.loads((bank/'probes.json').read_text());lookup={x['label']:x for x in probes}
assert len(probes)==24
for component in ['y','uv']:
 def value(label):return lookup[label]['probes'][component][0]['u32']
 assert value('sanity')==0x12345678 and value('metadata')==0xffffe000 and value('low13')==0 and value('prediction')==0 and value('weighted')==4 and value('shifted')==0
rows=[]
for d,component,base,nwords in [(12,'y',0x59fbf400,16),(13,'uv',0x59fe31c0,4)]:
 inp=next(old.glob(f'd{d}-input1-*.bin'));data=inp.read_bytes()
 neighbors=[]
 for k in range(8):
  i=lookup['index'+str(k)]['probes'][component][0]['u32'];v=lookup['raw'+str(k)]['probes'][component][0]['u32'];a=base+i*2
  cpu=struct.unpack_from('<h',data,i*2)[0]&0xffffffff
  assert v==cpu and (v&8191)==0 and struct.unpack('<h',cap(a,2))[0]&0xffffffff==v
  neighbors.append({'index_u16':i,'guest':hex(a),'captured_u16':struct.unpack('<H',cap(a,2))[0],'gpu_sign_extended':v,'low13':v&8191})
 groups=[]
 for g in [303,302]:
  i=g*nwords;raw=struct.unpack_from('<'+str(nwords)+'H',data,i*2);initial=list(struct.unpack('<'+str(nwords)+'H',cap(base+i*2,nwords*2)))
  groups.append({'group':g,'guest':hex(base+i*2),'gpu_metadata_u16':raw,'initial_metadata_u16':initial,'reconstruction_gate':bool(raw[0]&32768)})
 rows.append({'dispatch':d,'groups':groups,'neighbors_center_emitter':neighbors})
# Original ISA checks are on captured machine bytes; no reference is inferred from SPIR-V alone.
checks=[]
for d,pc in [(12,0xb04),(13,0xa78)]:
 b=(t78/f'd{d}-original-gcn.bin').read_bytes();op,literal=struct.unpack_from('<II',b,pc)
 assert literal==8191 and op>>25==27 # V_AND_B32 VOP2
 checks.append({'dispatch':d,'pc':hex(pc),'raw_opcode':hex(op),'literal':literal,'reference_low13':0xe000&literal})
trace=(repo/'tests/t78_masks/results/trace.log').read_text().splitlines();reads={}
for d in [12,13]:
 ops=[re.search(r'op=(\w+)',l)[1] for l in trace if l.startswith(f'T78_GCN n={d} ')]
 assert not any(x.startswith('IMAGE_') and x!='IMAGE_STORE' for x in ops)
 spv=Path('/home/icasula/e3-t77-bank-20261125a/'+('y' if d==12 else 'uv')+'.spvasm').read_text();assert 'OpImageRead' not in spv and 'OpImageFetch' not in spv and 'OpImageSample' not in spv
 reads[str(d)]={'original_image_reads':0,'original_image_stores':ops.count('IMAGE_STORE'),'translated_image_reads':0,'translated_image_stores':spv.count('OpImageWrite')}
# The control takes no reconstruction store: compare the entire32x32 group region.
control=[]
for prev,after,fn1,fn2,w,bpp,scale in [(9,12,'d09-image1-59906000.bin','d12-image0-59906000.bin',2880,1,1),(10,13,'d10-image1-59d81800.bin','d13-image0-59d81800.bin',1440,2,2)]:
 a=(old/fn1).read_bytes();b=(old/fn2).read_bytes();x=32*32//scale;y=3*32//scale;size=32//scale
 ia=b''.join(a[((y+j)*w+x)*bpp:((y+j)*w+x+size)*bpp] for j in range(size));ib=b''.join(b[((y+j)*w+x)*bpp:((y+j)*w+x+size)*bpp] for j in range(size));assert ia==ib
 cx=1040//scale;cy=112//scale;i=(cy*w+cx)*bpp;control.append({'previous_dispatch':prev,'reconstruction_dispatch':after,'equal_bytes':len(ia),'center_channels':list(b[i:i+bpp])})
a=(bank/'baseline/present-0.rgba').read_bytes();b=(old/'present-0.rgba').read_bytes();assert a==b
result={'metadata':rows,'original_gcn_low13_checks':checks,'original_surface_ops':reads,'control302':control,'baseline_changed_pixels':0,'capture_sha256':manifest['sha256'],'inputs_sha256':{p.name:sha(p) for p in old.glob('d1[23]-input*.bin')},'shader_sha256':{p.name:sha(p) for p in t78.glob('d1[23]-original-gcn.bin')}}
(out/'analysis.json').write_text(json.dumps(result,indent=2)+'\n');(out/'gpu-probes.json').write_text(json.dumps(probes,indent=2)+'\n');print('T87_PASS',reads,control)
