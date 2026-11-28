from pathlib import Path
import re,struct,json
root=Path(__file__).resolve().parents[2];out=root/'out/t740';run=out/'run02';trace=(out/'decoder02/trace.log').read_text()
pattern=r'T106_DC frame=1 x=1024 y=0 block=32 comp=0 sub=(\d+) q=8 pred=(-?\d+) residual=(-?\d+) sum=(-?\d+) min=0 max=2047 result=(\d+)'
dc={int(m[1]):dict(predictor=int(m[2]),residual=int(m[3]),result=int(m[5])) for m in re.finditer(pattern,trace)};assert len(dc)==16
ac=re.search(r'T740_AC x=1024 y=0 sub=0 dc=83 coeff=(.*)',trace);coeff=[int(x) for x in ac[1].split(',') if x];assert coeff==[83*8+32]+[0]*63
repos=[0,1,4,5,2,3,6,7,8,9,12,13,10,11,14,15]
def table(directory,phase):
 p=directory/('t740-02-'+phase+'-b1-58a59b00.gpu');return list(struct.unpack_from('<16H',p.read_bytes(),32*32))
pre=table(run,'pre');post=table(run,'post');cpu=[dc[i]['result'] for i in range(16)]
assert all((v&8191)==0 for v in pre);assert all(x['residual']==0 for x in dc.values())
assert post[0]==0xe2a2 and cpu[0]==83
ref=(out/'ffmpeg-first.yuv').read_bytes();gpu=(run/'t740-03-post-i0-583a0700.gpu').read_bytes();assert ref[1024]==10 and gpu[1024]==84
result=dict(block=32,x=1024,y=0,flags='0x80',q=8,cpu_dc_decoder_order=dc,cpu_dc_decoder_order_vector=cpu,gpu_input_packed=pre,gpu_output_packed=post,gpu_output_dc_decoder_order=[v&8191 for v in post],cpu_coefficients_sub0=coeff,cpu_idct_pixel=(coeff[0]>>6),cpu_reference_pixel=ref[1024],gpu_pre_deblocking_pixel=gpu[1024],interpretation='CPU DC=83, GPU packed DC=674: divergence exists before pass 3; CPU AC[1..63] all zero. P2 input residuals agree at zero. Table slots use decoder order; luma_repos maps slots to pixels only. Upper packed flags are retained, only low 13 bits compared.',scope='This demonstrates a wrong P2 output or its interpretation; does not yet distinguish LDS synchronization from addressing or predecessor semantics.')
candidate=out/'lds-run02'
if (candidate/'t740-02-post-b1-58a59b00.gpu').exists():
 fixed=table(candidate,'post');result['candidate_dc_decoder_order']=[v&8191 for v in fixed];result['candidate_all16_equal_cpu']=[v&8191 for v in fixed]==cpu
 result['candidate_Y_pixel']=(candidate/'t740-03-post-i0-583a0700.gpu').read_bytes()[1024]
(out/'dc-comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
