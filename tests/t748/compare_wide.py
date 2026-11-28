#!/usr/bin/env python3
"""Coefficient and pre-deblock pixel evidence; deliberately no acceptance tolerance."""
from pathlib import Path
import re,json,struct,hashlib,subprocess,collections
root=Path(__file__).resolve().parents[2];out=root/'out/t748';trace=(out/'wide-reference/trace.log').read_text()
sha=lambda b:hashlib.sha256(b).hexdigest()
coeff={tuple(map(int,m.groups()[:4])):[int(x) for x in m[6].split(',') if x] for m in re.finditer(r'T740_AC frame=(\d+) x=(\d+) y=(\d+) sub=(\d+) dc=(\d+) coeff=(.*)',trace)}
pixels={tuple(map(int,m.groups()[:4])):[int(x) for x in m[5].split(',') if x] for m in re.finditer(r'T748_PIX frame=(\d+) x=(\d+) y=(\d+) sub=(\d+) pixels=(.*)',trace)}
assert coeff.keys()==pixels.keys();assert {k[0] for k in coeff}=={1,2,3,4}
old=Path('/home/icasula/e3-t740-bink-y/out/t740');repos=[0,1,4,5,2,3,6,7,8,9,12,13,10,11,14,15]
runs={'baseline':old/'run02','candidate':old/'lds-run02','repeat':out/'repeat01'}
tables={n:(p/'t740-02-post-b1-58a59b00.gpu').read_bytes() for n,p in runs.items()}
ys={n:(p/'t740-03-post-i0-583a0700.gpu').read_bytes() for n,p in runs.items()}
rows=[]
for k,c in coeff.items():
 f,x,y,sub=k;px=pixels[k];assert len(c)==len(px)==64
 ac=any(c[1:]);dc=(c[0]-32)//8;assert c[0]==dc*8+32
 row=dict(frame=f,x=x,y=y,sub=sub,dc=dc,coefficients=c,cpu_pre_deblock_pixels=px,has_AC=ac)
 if not ac:assert px==[max(0,min(255,c[0]>>6))]*64
 if f==1:
  pos=repos[sub];xx=x+pos%4*8;yy=y+pos//4*8;idx=[(yy+j)*2880+xx+i for j in range(8) for i in range(8)]
  row['gpu']={}
  for n in runs:
   packed=struct.unpack_from('<H',tables[n],((y//32)*90+x//32)*32+sub*2)[0]
   delta=[ys[n][i]-v for i,v in zip(idx,px)]
   row['gpu'][n]=dict(dc=packed&8191,dc_equal=(packed&8191)==dc,pixel_mismatches=sum(v!=0 for v in delta),max_abs=max(map(abs,delta)),signed_delta_counts=dict(collections.Counter(delta)))
 rows.append(row)
# Existing T630/T603 receipts are verified as historical evidence, not rerun acceptance.
historical=json.loads(subprocess.check_output(['git','show','ca021338:tests/t235/evidence/t603-lds/isolated.json'],cwd=root))
checks=[]
for group,items in historical['runs'].items():
 for item in items:
  p=Path(item['path']);checks.append(dict(case=group,path=str(p),present=p.exists(),hash_matches=p.exists() and sha(p.read_bytes())==item['sha256']))
source=(old/'lds-minimal/barrier.cpp').read_text();original=Path('/home/icasula/e2-t721-pc-runtime/out/t721/overlay/src/shader_recompiler/ir/passes/shared_memory_barrier_pass.cpp').read_text()
assert source==original.replace('shared_memory_size == 0 || threadgroup_size > GcnSubgroupSize ||','shared_memory_size == 0 ||')
first=[v for v in rows if v['frame']==1]
summary=dict(cpu_subblocks_by_frame=dict(collections.Counter(k[0] for k in coeff)),cpu_AC_subblocks_by_frame=dict(collections.Counter(v['frame'] for v in rows if v['has_AC'])),first_frame={n:dict(dc_matches=sum(v['gpu'][n]['dc_equal'] for v in first),subblocks=len(first),pixel_mismatches=sum(v['gpu'][n]['pixel_mismatches'] for v in first),max_abs=max(v['gpu'][n]['max_abs'] for v in first)) for n in runs})
asm=Path('/home/icasula/e3-t603-controls2/op70.spvasm-numeric').read_text();assert 'OpExecutionMode (80, 17, 8, 8, 1)' in asm
result=dict(historical_op70_workgroup=[8,8,1],historical_op70_source_path_unchanged=True,status='LIMITED_NOT_PROMOTED',summary=summary,rounding='Reference unchanged: DC coefficient=8*dc+32; DC-only clip_u8(coefficient arithmetic_shift_right 6). AC uses original experimental integer bink2g_idct_put, sampled immediately after call. Signed delta histogram explicit; zero tolerance.',rows=rows,historical_T603_T630=checks,source_sha256=sha(source.encode()),scope='Only the >64 guard is removed. Stage/profile/no-LDS and <=64 workgroups have identical source control flow. Historical op70 receipts do not execute this candidate.',limits=['GPU frame 2..4 not captured: CPU-only references do not validate multi-frame GPU.','GPU AC coefficient unpacking not established: AC validated by pre-deblocking pixels only.','No new T603/T630 candidate replay: source equivalence for <=64 is not runtime acceptance.','Experimental reference is not an independent complete Bink oracle; no promotion, NRO or integration.'])
(out/'wide-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(summary,indent=2))
