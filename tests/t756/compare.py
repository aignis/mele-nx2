"""Read-only stage diagnostic; no GPU execution. External preserved T751/T748 banks."""
from pathlib import Path
import re,struct,json,hashlib,gzip
R=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run')
T=Path('/home/icasula/e3-t748-lds-verification/out/t748/wide-reference/trace.log')
repos=[0,1,4,5,2,3,6,7,8,9,12,13,10,11,14,15]
receipts={}
def read(p):
 b=p.read_bytes();receipts[str(p)]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()};return b
trace=read(T).decode();start=trace.index('T106_BLOCK frame=2 x=1024 y=0');part=trace[start:];part=part[:part.index('T106_BLOCK',1)]
inputs=[list(map(int,m.groups())) for m in re.finditer(r'T106_INPUT comp=0 sub=(\d+) LT=(-?\d+) L=(-?\d+) T=(-?\d+) residual=(-?\d+)',part)];assert len(inputs)==16
pre=read(R/'t740-11-pre-b1-59fbf400.gpu');post=read(R/'t740-11-post-b1-59fbf400.gpu')
def block(b,n):return list(struct.unpack_from('<16H',b,n*32))
left=block(pre,31);target=block(pre,32);actual=block(post,32)
cpuL=[x[2] for x in inputs];gpuL=[left[i]&8191 for i in repos]
def pred(a,b):return min(max(a,b),max(min(a,b),2*a-b))
assert cpuL[5]==80 and cpuL[7]==96 and gpuL[5]==88 and gpuL[7]==94
assert pred(cpuL[5],cpuL[7])==80 and pred(gpuL[5],gpuL[7])==88
assert all(v==0xe000 for v in target) and actual[0]&8191==88
im=read(R/'t740-09-post-i0-583a0700.gpu')
def avg(sub):
 pos=repos[sub];x=992+pos%4*8;y=pos//4*8;cols=[]
 for i in range(8):
  a=[im[(y+j)*2880+x+i] for j in range(8)]
  while len(a)>1:a=[(a[j]+a[j+1]+1)>>1 for j in range(0,len(a),2)]
  cols.append(a[0])
 return sum(cols)
rows=json.loads(gzip.decompress(read(Path('/home/icasula/e3-t751-bink-multiframe/tests/t748/evidence/wide-verification.json.gz'))))['rows'];ac=next(x for x in rows if x['has_AC'])
result={'status':'PARTIAL_NO_ORACLE_NO_PROMOTION','cpu_inputs_decoder_order':inputs,'gpu_left_decoder_order':gpuL,'gpu_left_raw_spatial_order':left,'gpu_target_input':target,'gpu_target_output':actual,'stage_sub0':{'flags_cpu':128,'gpu_high_bits_hex':hex(target[0]&0xe000),'residual_cpu':0,'residual_gpu_low13':0,'cpu_predictor':80,'gpu_neighbors_through_cpu_predictor':88,'gpu_result':actual[0]&8191,'first_divergent_operand':'L[5], CPU 80 / GPU 88 before pass11; L[7] CPU96 / GPU94','gpu_source_image_nested_average_L5_L7':[avg(5),avg(7)]},'unused_top':{'cpu_LT':[v[1] for v in inputs],'cpu_T':[v[3] for v in inputs],'gpu':'Not reconstructed: slice-top flag makes T/LT unused; table retains unrelated rows, not an established previous-row state.'},'AC_case':{k:ac[k] for k in ['frame','x','y','sub','coefficients','cpu_pre_deblock_pixels']},'gaps':['GPU flags high bits 0xe000 are not independently decoded into guest flags 0x80.','Neighbor reconstructed-image provenance/motion/filtering needs comparison before treating either decoder as correct.','GPU AC buffer is captured (pass3 b2, 10024560 bytes), but its block directory, sparse coding, scan and quantization are not decoded independently. No 64 GPU coefficients or identical-vector dual-IDCT comparison established. Existing gfx803 disassembly is not valid gfx700 evidence.'],'receipts':receipts}
p=Path(__file__).parent/'evidence.json';p.write_text(json.dumps(result,indent=2));print(json.dumps(result['stage_sub0'],indent=2))
