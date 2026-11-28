#!/usr/bin/env python3
"""Correct table ordering; trace earliest sampled divergence without renders."""
from pathlib import Path
import json,gzip,struct,hashlib,re,subprocess,sys
from dc_only import dc_only
ROOT=Path(__file__).resolve().parents[2];BANK=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run');receipts={}
def read(p):
 b=p.read_bytes();receipts[str(p)]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()};return b
repos=[0,1,4,5,2,3,6,7,8,9,12,13,10,11,14,15]
reference=json.loads(gzip.decompress(read(ROOT/'tests/t748/evidence/wide-verification.json.gz')))['rows']
prior=json.loads(gzip.decompress(read(ROOT/'tests/t751/evidence/comparison.json.gz')))['candidate']['rows']
tables=[]
for p in sorted(BANK.glob('*post-b1-*.txt')):
 if 'shader=50707da1 ' in p.read_text():tables.append(p.with_suffix('.gpu'))
assert len(tables)==5;tables=[read(p) for p in tables]
rows=[]
for c in reference:
 f,x,y,s=(c[k] for k in ['frame','x','y','sub']);off=((y//32)*90+x//32)*32
 raw=struct.unpack_from('<16H',tables[f-1],off);actual=raw[s]&8191;wrong=raw[repos[s]]&8191
 rows.append(dict(frame=f,x=x,y=y,sub=s,cpu_dc=c['dc'],gpu_dc=actual,delta=actual-c['dc'],hypothetical_reindexed_dc=wrong,has_AC=c['has_AC']))
summary=[]
for f in range(1,5):
 a=[x for x in rows if x['frame']==f];old=[x for x in prior if x['frame']==f]
 assert all(next(x for x in a if (x['x'],x['y'],x['sub'])==(o['x'],o['y'],o['sub']))['gpu_dc']==o['gpu_dc'] for o in old)
 summary.append(dict(frame=f,samples=len(a),dc_equal=sum(x['delta']==0 for x in a),delta_set=sorted(set(x['delta'] for x in a)),hypothetical_reindexed_equal=sum(x['hypothetical_reindexed_dc']==x['cpu_dc'] for x in a),T751_metrics_unchanged=True,pixel_mismatches=sum(x['mismatches'] for x in old),max_pixel_difference=max(x['max_abs'] for x in old)))
firstdc=next(x for x in sorted(rows,key=lambda x:(x['frame'],x['y'],x['x'],x['sub'])) if x['delta'])
assert (firstdc['frame'],firstdc['x'],firstdc['y'],firstdc['sub'])==(2,1024,0,0)
firstpx=next(x for x in sorted(prior,key=lambda x:(x['frame'],x['y'],x['x'],x['sub'])) if x['mismatches'])
assert (firstpx['frame'],firstpx['x'],firstpx['y'],firstpx['sub'])==(1,992,0,0)
table=read(BANK/'t740-03-pre-b1-58a59b00.gpu');constants=read(BANK/'t740-03-pre-b0-4f200e00.gpu')
images={p:read(BANK/p) for p in ['t740-03-post-i0-583a0700.gpu','t740-07-post-i0-583a0700.gpu','t740-09-post-i0-583a0700.gpu']}
cpu_final=read(Path('/home/icasula/e3-t748-lds-verification/out/t748/wide-reference/exact2.yuv'));assert len(cpu_final)==2880*1620*3//2*4
trace=read(Path('/home/icasula/e3-t748-lds-verification/out/t748/wide-reference/trace.log')).decode()
assert 'T106_BLOCK frame=2 x=992 y=0 type=1 flags=80' in trace
assert 'T106_DC frame=2 x=1024 y=0 block=32 comp=0 sub=0 q=8 pred=80 residual=0' in trace
source=read(Path('/home/icasula/e3-t80-ffmpeg/libavcodec/bink2g.h')).decode()
def pix(b,sub):
 pos=repos[sub];x=992+pos%4*8;y=pos//4*8;return [b[(y+j)*2880+x+i] for j in range(8) for i in range(8)]
def average(v):
 total=0
 for x in range(8):
  a=[v[y*8+x] for y in range(8)]
  while len(a)>1:a=[(a[j]+a[j+1]+1)>>1 for j in range(0,len(a),2)]
  total+=a[0]
 return total
cases=[]
for sub in [0,5,7]:
 ref=next(c for c in reference if (c['frame'],c['x'],c['y'],c['sub'])==(1,992,0,sub));calc=dc_only(table,constants,31,0,sub)
 actual=[pix(im,sub) for im in images.values()];assert actual[0]==actual[1]==actual[2]==calc['pixels']
 cpu1=pix(cpu_final,sub);cpu2=pix(cpu_final[6998400:],sub)
 assert cpu1==cpu2==ref['cpu_pre_deblock_pixels']
 assert not ref['has_AC'] and ref['coefficients']==[ref['dc']*8+32]+[0]*63
 assert cpu1==[ref['coefficients'][0]>>6]*64
 cases.append(dict(sub=sub,dc_equal=ref['dc']==(calc['packed']&8191),cpu_dc=ref['dc'],CPU_plain_IDCT_pixels=cpu1,GPU_DC_only_interpolation=calc,shader_vs_capture_mismatches=0,frame1_predeblock_postdeblock_frame2_skip_identical=True,cpu_frame1_frame2_skip_identical=True,CPU_average=average(cpu2),GPU_average=average(actual[2])))
# Cross-check the port against every captured frame1 DC-only reference sample.
dc_only_count=0;plain_idct_diff_blocks=0;interpolation_diff_pixels=0
for ref in reference:
 if ref['frame']!=1 or ref['has_AC']:continue
 calc=dc_only(table,constants,ref['x']//32,ref['y']//32,ref['sub'])
 pos=repos[ref['sub']];xx=ref['x']+pos%4*8;yy=ref['y']+pos//4*8;im=next(iter(images.values()))
 captured=[im[(yy+j)*2880+xx+i] for j in range(8) for i in range(8)]
 assert calc['pixels']==captured
 dc_only_count+=1
 delta=sum(a!=b for a,b in zip(captured,ref['cpu_pre_deblock_pixels']))
 plain_idct_diff_blocks+=bool(delta);interpolation_diff_pixels+=delta
assert dc_only_count==164
pre=read(BANK/'t740-11-pre-b1-59fbf400.gpu');left=list(struct.unpack_from('<16H',pre,31*32))
assert [cases[i]['GPU_average'] for i in [1,2]]==[left[5]&8191,left[7]&8191]==[88,94]
assert [cases[i]['CPU_average'] for i in [1,2]]==[80,96]
def pred(a,b):return min(max(a,b),max(min(a,b),2*a-b))
assert pred(80,96)==80 and pred(88,94)==88
# Reuse exact C and shader scalar IDCT from T759 on its identical captured AC vector.
subprocess.run([sys.executable,str(ROOT/'tests/t759/compare.py')],check=True,stdout=subprocess.DEVNULL)
idct=json.loads((ROOT/'tests/t759/evidence/comparison.json').read_text())
result=dict(status='EXPLAINED_OBSERVED_REFERENCE_DIVERGENCE_NOT_CODEC_ORACLE',table_order='Decoder sub order directly; luma_repos only maps a subblock to image coordinates.',summary=summary,changed_conclusions=['T751 DC counts, deltas, and pixel metrics do not change: it already indexed table by sub directly.','T756 full gpu_left_decoder_order array was wrong; corrected to direct indexing. L5=88/L7=94 remain valid because swapped entries coincidentally match.','Do not attribute sampled DC-only pixel differences to IDCT rounding: shader uses a separate spatial interpolation branch absent in experimental CPU reference.','T759 identical AC-vector IDCT finding remains valid; does not cover shader DC-only branch.'],first_sampled_DC_difference=firstdc,first_sampled_pixel_difference=firstpx,DC_only_cases=cases,frame1_DC_only_crosscheck=dict(samples=dc_only_count,shader_port_capture_mismatches=0,blocks_different_from_plain_IDCT=plain_idct_diff_blocks,pixels_different_from_plain_IDCT=interpolation_diff_pixels),temporal_chain=['Frame1 identical DC and zero AC -> CPU flat IDCT versus GPU neighbor-dependent DC-only interpolation; first sampled pixel difference before deblocking.','Captured frame1 post-deblock and frame2 pre-prediction images preserve the same 64 pixels at L5/L7. CPU frame1/frame2 final images likewise preserve their flat values; SKIP in CPU trace at x992.','Same nested integer average -> CPU L5/L7=80/96, GPU=88/94; pre50707da1 table agrees with GPU image averages.','Identical predictor function + residual0 -> CPU80 versus GPU88 at frame2/x1024/sub0.'],first_stage_cause='DC-only reconstruction semantics differ: CPU experimental intra path always applies bink2g_idct_put; shader packed>=0xe000 selects neighbor-dependent interpolation, not the AC IDCT. No evidence from this chain of an erroneous GPU predictor or AC IDCT.',remaining_gap='No independent guest-codec specification/oracle to certify which DC-only behavior is normative. First means earliest in sampled CPU trace, not global first pixel across the full movie.',AC_IDCT_recheck={k:idct[k] for k in ['coefficient_mismatches','pass1_mismatches','before_shift_mismatches','pass2_mismatches','pixel_mismatches']},rows=rows,receipts=receipts)
out=Path(__file__).parent/'evidence';out.mkdir(exist_ok=True);(out/'comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(summary,indent=2));print(result['first_stage_cause'])
