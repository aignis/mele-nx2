#!/usr/bin/env python3
"""Verify the isolated LDS experiment; no preserved inputs are written."""
from pathlib import Path
import json,hashlib,struct,re,argparse
p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,default=Path('/home/icasula/e3-t740-bink-y/out/t740/lds-run02'));p.add_argument('--repeat',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[2];out=root/'out/t748';out.mkdir(parents=True,exist_ok=True)
old=Path('/home/icasula/e3-t740-bink-y/out/t740');base=old/'run02';cand=a.candidate
sha=lambda b:hashlib.sha256(b).hexdigest()
trace=(old/'decoder02/trace.log').read_text();cpu={int(m[1]):int(m[2]) for m in re.finditer(r'T106_DC frame=1 x=1024 y=0 block=32 comp=0 sub=(\d+) .*?result=(\d+)',trace)};assert len(cpu)==16
expected=[cpu[i] for i in range(16)]
coeff={int(m[1]):[int(v) for v in m[2].split(',') if v] for m in re.finditer(r'T740_AC x=1024 y=0 sub=(\d+) dc=\d+ coeff=(.*)',trace)};assert len(coeff)==16
for i,c in coeff.items():assert c==[cpu[i]*8+32]+[0]*63
repos=[0,1,4,5,2,3,6,7,8,9,12,13,10,11,14,15]
def packed(run):return list(struct.unpack_from('<16H',(run/'t740-02-post-b1-58a59b00.gpu').read_bytes(),32*32))
before=packed(base);after=packed(cand);assert [v&8191 for v in after]==expected;assert [v&~8191 for v in before]==[v&~8191 for v in after]
# P2 inputs are unchanged. The produced table is passed unchanged to P3.
inputs=[]
for p in sorted(base.glob('t740-02-pre-b*.gpu')):
 raw=p.read_bytes();assert (cand/p.name).read_bytes()==raw;inputs.append(dict(name=p.name,bytes=len(raw),sha256=sha(raw)))
table=(cand/'t740-03-pre-b1-58a59b00.gpu').read_bytes();assert (cand/'t740-02-post-b1-58a59b00.gpu').read_bytes()[:len(table)]==table
ref=(old/'ffmpeg-first.yuv').read_bytes()[:2880*1620];assert len(ref)==2880*1620
control=json.loads((old/'decoder02/control.json').read_text());assert control['first_frame_identical']
coords=[y*2880+x for y in range(32) for x in range(1024,1056)]
metrics={}
for label,run in [('baseline',base),('candidate',cand)]:
 raw=(run/'t740-03-post-i0-583a0700.gpu').read_bytes();deltas=[abs(raw[i]-ref[i]) for i in coords]
 metrics[label]=dict(block32_mismatches=sum(v!=0 for v in deltas),block32_max_abs=max(deltas),block32_abs_sum=sum(deltas),pixel_1024_0=raw[1024],visible_Y_mae=sum(abs(x-y) for x,y in zip(raw,ref))/len(ref),present_sha256=sha((run/'present-1.rgba').read_bytes()))
assert metrics['candidate']['pixel_1024_0']==ref[1024]==10
assert metrics['candidate']['block32_max_abs']==1
# The old comparison incorrectly applied luma_repos to the table. Only pixel placement
# uses luma_repos; table slots and CPU trace use the same decoder subblock order.
subblocks=[]
for i,pos in enumerate(repos):
 x=1024+pos%4*8;y=pos//4*8;assert ref[y*2880+x]==(coeff[i][0]>>6)
 subblocks.append(dict(table_slot=i,x=x,y=y,dc=cpu[i],idct_rounding='(dc*8+32)>>6',cpu_pixel=ref[y*2880+x]))
repeat=None
if a.repeat:
 assert packed(a.repeat)==after
 assert (a.repeat/'present-1.rgba').read_bytes()==(cand/'present-1.rgba').read_bytes()
 for p in cand.glob('t740-*-post-*.gpu'):assert (a.repeat/p.name).read_bytes()==p.read_bytes()
 repeat=dict(present_and_all_post_readbacks_identical=True,path=str(a.repeat))
# Confirm the tested compiler source differs only in the excluded workgroup condition.
j=json.loads((old/'lds-minimal/compile.json').read_text());source=Path(j[j.index('-c')+1]).read_text()
original=Path('/home/icasula/e2-t721-pc-runtime/out/t721/overlay/src/shader_recompiler/ir/passes/shared_memory_barrier_pass.cpp').read_text()
assert source==original.replace('shared_memory_size == 0 || threadgroup_size > GcnSubgroupSize ||','shared_memory_size == 0 ||')
result=dict(status='PASS',cpu_dc_decoder_order=expected,baseline_dc=[v&8191 for v in before],candidate_dc=[v&8191 for v in after],all16_dc_equal=True,all16_cpu_AC_zero=True,packed_flags_preserved=True,p2_inputs=inputs,p2_to_p3_table_bytes=len(table),subblocks=subblocks,metrics=metrics,repeat=repeat,binary_sha256=sha((old/'lds-minimal/lift-host').read_bytes()),limits=['Only first-frame block32 DC/AC traced; no wider LDS acceptance.','CPU reference is experimental Bink2 without in-loop deblocking.','192/1024 block pixels still differ by 1 before later deblocking; no bit-exact IDCT or full-frame verdict.','No production integration, NRO or console validation.'],correction_to_T740='Earlier spatial-order comparison was wrong: table uses decoder order, luma_repos only maps decoder slots to pixels.')
(out/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(dict(status=result['status'],all16_dc_equal=True,metrics=metrics,repeat=repeat),indent=2))
