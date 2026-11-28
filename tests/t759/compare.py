#!/usr/bin/env python3
"""Offline AC unpack + CPU C / GPU scalar IDCT; no render, no Vulkan dispatch.
GPU equations transcribed from preserved 6fda3731 SPIR-V (IDs below).
CPU function extracted unchanged from experimental FFmpeg, LGPL-2.1-or-later.
"""
from pathlib import Path
import struct,json,hashlib,subprocess,re,gzip
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t759';OUT.mkdir(parents=True,exist_ok=True)
BANK=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run')
receipts={}
def read(p):
 b=p.read_bytes();receipts[str(p)]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()};return b
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
ac=read(BANK/'t740-03-pre-b2-58a8f7c0.gpu');scan=list(struct.unpack('<64H',read(BANK/'t740-03-pre-b3-5ae6c000.gpu')))
table=read(BANK/'t740-03-pre-b1-58a59b00.gpu')
# SPIR-V %186=group.x+width*group.y; %211=directory[group];
# %223=2*pointer+2 (16-bit units), %224=block-presence mask.
# %238 reads two dwords per present block, then %311 starts packed int16 payload.
block=64;sub=10;ptr=u32(ac,block*4);mask=u32(ac,ptr*4);p=ptr*4+4;masks=[]
for i in range(16):
 m=struct.unpack_from('<Q',ac,p)[0] if mask>>i&1 else 0;masks.append(m)
 if mask>>i&1:p+=8
payload=p;vectors=[];ranges=[]
for i,m in enumerate(masks):
 v=[0]*64;start=p
 for k in range(64):
  if m>>k&1:
   value=struct.unpack_from('<h',ac,p)[0];p+=2
   # shader writes shared[128/4 + scan[k] + sub_in_batch].
   # scan stride 8 interleaves eight blocks. Divide by 8, then
   # transpose to experimental CPU coefficient memory order.
   j=scan[k]//8;v[(j%8)*8+j//8]=value
 packed=struct.unpack_from('<H',table,block*32+i*2)[0]
 v[0]=(packed&8191)*8+32;vectors.append(v);ranges.append([start,p])
v=vectors[sub];assert len(v)==64 and any(v[1:])
reference=json.loads(gzip.decompress(read(Path('/home/icasula/e3-t751-bink-multiframe/tests/t748/evidence/wide-verification.json.gz'))))['rows']
ref=next(x for x in reference if (x['frame'],x['x'],x['y'],x['sub'])==(1,2048,0,10));assert v==ref['coefficients']
source=read(Path('/home/icasula/e3-t80-ffmpeg/libavcodec/bink2g.h')).decode()
a=source.index('static inline void bink2g_idct_1d');b=source.index('static void bink2g_idct_put',a);fn=source[a:b]
scan_cpu=list(map(int,re.findall(r'\d+',source.split('static const uint8_t bink2g_scan[64] = {')[1].split('}')[0])))
assert [((x//8)%8)*8+(x//8)//8 for x in scan]==scan_cpu
# Execute the original C arithmetic, including int16_t storage after each pass.
harness='#include <stdint.h>\n#include <stdio.h>\n'+fn+'\nint main(){int16_t b[64]={'+','.join(map(str,v))+'};for(int i=0;i<8;i++)bink2g_idct_1d(b+i,8,0);for(int i=0;i<64;i++)printf("%d,",b[i]);puts("");int16_t raw[64];for(int i=0;i<64;i++)raw[i]=b[i];for(int i=0;i<8;i++)bink2g_idct_1d(raw+i*8,1,0);for(int i=0;i<64;i++)printf("%d,",raw[i]);puts("");for(int i=0;i<8;i++)bink2g_idct_1d(b+i*8,1,6);for(int i=0;i<64;i++)printf("%d,",b[i]);puts("");}\n'
(OUT/'cpu.c').write_text(harness);subprocess.run(['clang-19','-O2',str(OUT/'cpu.c'),'-o',str(OUT/'cpu')],check=True)
lines=subprocess.check_output([str(OUT/'cpu')],text=True).splitlines();cpu1,cpu_raw,cpu2=[[int(x) for x in l.split(',') if x] for l in lines]
def gpu1d(x):
 # SPIR-V %815,%820,%835,%829 = x3,x5,x7,x1.
 # uint operations wrap at 32 bits; signed shifts below. Values of
 # this captured block stay in signed range, asserted at both passes.
 t830=x[3]+x[5];t836=x[3]-x[5];t837=x[7]+t836
 t838=x[1]+t830;t839=x[1]-t830;t846=t836-x[7]
 t844=t837>>2;t861=t838>>2
 t870=t844+t861-(t838>>4)+t838
 t871=-(t839>>2)-(t839>>4)-t846+t839
 t876=-(t846>>2)-(t846>>4)+t839+t846
 t877=x[0]+x[4];t878=x[0]-x[4]
 t883=x[2]+(x[6]>>1)+(x[2]>>2)
 t885=(x[2]>>1)-(x[6]+(x[6]>>2))
 t886=t877+t883;t887=t877-t883
 t888=t861-(t844-(t837>>4)+t837)
 t892=t878+t885;t893=t878-t885
 return [t870+t886,t876+t892,t871+t893,t888+t887,t887-t888,t893-t871,t892-t876,t886-t870]
# CPU memory order is transposed against shader frequency storage.
gpu1=v.copy()
for i in range(8):
 y=gpu1d([v[i+k*8] for k in range(8)])
 for k,z in enumerate(y):gpu1[i+k*8]=z
assert all(-32768<=z<=32767 for z in gpu1)
gpu_unshift=[]
for i in range(8):gpu_unshift+=gpu1d(gpu1[i*8:i*8+8])
assert all(-2**31<=z<2**31 for z in gpu_unshift)
gpu2=[x>>6 for x in gpu_unshift];assert all(-32768<=z<=32767 for z in gpu2)
def pixels(b):return [max(0,min(255,b[x*8+y])) for y in range(8) for x in range(8)]
cpu_pixels=pixels(cpu2);gpu_pixels=pixels(gpu2)
image=read(BANK/'t740-03-post-i0-583a0700.gpu');captured=[image[(24+y)*2880+2048+x] for y in range(8) for x in range(8)]
assert cpu1==gpu1 and cpu_raw==gpu_unshift and cpu2==gpu2
assert cpu_pixels==gpu_pixels==captured==ref['cpu_pre_deblock_pixels']
# Retain SPIR-V semantic evidence and shader identity without executing it.
native=next(Path('/home/icasula/e3-t721-present-corruption/out/t721/prior-bink-replay').rglob('*6fda3731*.spv'));blob=read(native);magic=blob.index(struct.pack('<I',0x07230203));(OUT/'Y.spv').write_bytes(blob[magic:])
# Preserve the exact shader equations used for the independent scalar port.
dis=Path('/home/icasula/e3-t480-tools/usr/bin/spirv-dis')
subprocess.run([str(dis),str(OUT/'Y.spv'),'-o',str(OUT/'Y.spvasm')],check=True)
assembly=(OUT/'Y.spvasm').read_bytes()
e=Path(__file__).parent/'evidence';e.mkdir(exist_ok=True)
(e/'shader.spvasm.gz').write_bytes(gzip.compress(assembly,mtime=0))
result={'case':{'frame':1,'x':2048,'y':0,'sub':sub,'block':block},'mode':'offline scalar evaluation, not new GPU execution','directory':{'pointer_dwords':ptr,'presence_mask':hex(mask),'coefficient_mask':hex(masks[sub]),'payload_start_bytes':payload,'selected_range_bytes':ranges[sub]},'normalization':{'scan_gpu':scan,'scan_cpu':scan_cpu,'mapping':'GPU scan/8 transposed equals CPU scan; signed little-endian int16 AC; already dequantized, scale 1; DC=(packed&8191)*8+32','packed_dc':struct.unpack_from('<H',table,block*32+sub*2)[0],'coefficient_order':'experimental CPU transposed memory order'},'coefficients64':v,'coefficient_mismatches':0,'cpu_pass1_int16':cpu1,'gpu_pass1_int32':gpu1,'pass1_mismatches':0,'gpu_pass2_before_shift':gpu_unshift,'cpu_pass2_before_shift':cpu_raw,'before_shift_mismatches':0,'discarded_low6_bits':[z&63 for z in gpu_unshift],'cpu_pass2_shift6_int16':cpu2,'gpu_pass2_shift6':gpu2,'pass2_mismatches':0,'rounding':'Both use signed arithmetic floor shifts at each butterfly; DC +32 is included once before both transforms; final >>6, no further +32. All first-pass values fit int16; no narrowing divergence in this block.','cpu_pixels_clipped':cpu_pixels,'gpu_pixels_clipped':gpu_pixels,'captured_gpu_pixels':captured,'pixel_mismatches':0,'clipped_values':sum(x<0 or x>255 for x in gpu2),'shader_magic_offset':magic,'shader_spirv_sha256':hashlib.sha256(blob[magic:]).hexdigest(),'shader_assembly_sha256':hashlib.sha256(assembly).hexdigest(),'conclusion':'No divergence in coefficient normalization, either IDCT pass, shift or clipping for this captured AC block. Does not validate all blocks or DC-only interpolation branch.','limits':['GPU scalar arithmetic transcribed from preserved shader; intermediate shader values were not read back. Final result checked against existing GPU capture.','Reference decoder remains experimental, not an accredited oracle.','T756 reindexed left-table array with luma_repos; shader indexes table directly in decoder order. L5/L7 numerical result survives coincident equal entries, but general neighbor-array ordering needs correction; no temporal analysis performed.'],'receipts':receipts}
(OUT/'comparison.json').write_text(json.dumps(result,indent=2));e=Path(__file__).parent/'evidence';e.mkdir(exist_ok=True);(e/'comparison.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k] for k in ['case','directory','coefficient_mismatches','pass1_mismatches','pass2_mismatches','pixel_mismatches','clipped_values','conclusion']},indent=2))
