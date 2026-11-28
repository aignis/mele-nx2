from pathlib import Path
import json,hashlib,gzip,collections
r=Path(__file__).resolve().parents[2];o=r/'out/t751';e=r/'tests/t751/evidence';e.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
comparison=json.loads((o/'comparison.json').read_text());a=o/'candidate-run';b=o/'repeat-run';post=list(a.glob('t740-*-post-*.gpu'))
assert len(post)>=200
assert all(p.read_bytes()==(b/p.name).read_bytes() for p in post)
assert all(p.read_bytes()==(b/p.name).read_bytes() for p in a.glob('present-*.rgba'))
assert sha(a/'present-1.rgba')=='213768ce80e8bcd30b676b9fbbe3c1e3cdcfbb1ca318801270d7242efdb4949d'
assert sha(o/'baseline-run/present-1.rgba')=='5bb942245a6e263a4b6f81663f2f55016d9452c90c959b09b7e5c1528c6e771d'
hist=json.loads((o/'historical/result.json').read_text());assert len(hist['runs'])==6
assert all(x['different_records']==0 for x in hist['trace_comparison'])
assert all(x['sha256']=='d8c68af6adb13af02963f30f130005f80bf40292ff4d2749f33e4767e133240a' for run in hist['runs'] for x in run['images'])
iso=json.loads((o/'isolated/result.json').read_text());assert len(iso['runs'])==14
assert len({x['sha256'] for x in iso['runs'] if x['case'].startswith('barriers')})==1
assert all(x['sha256']=='4c443dbe923209b28d5593a559eafbbb6733e806fb55bdcd03e445a06268a323' for x in iso['runs'] if x['case'].startswith('barriers'))
summary={}
for name,j in comparison.items():
 frames=[]
 for f in range(1,5):
  rows=[x for x in j['rows'] if x['frame']==f];assert not any(x.get('missing_frame') for x in rows)
  counts=collections.Counter()
  for x in rows:counts.update({int(k):v for k,v in x['signed_delta_counts'].items()})
  frames.append(dict(frame=f,subblocks=len(rows),dc_matches=sum(x.get('dc_equal',False) for x in rows),AC_subblocks=sum(x['has_AC'] for x in rows),pixel_mismatches=sum(x['mismatches'] for x in rows),max_abs=max(x['max_abs'] for x in rows),signed_delta_counts=dict(counts)))
 summary[name]=dict(frames=frames,presents=j['presents'])
result=dict(task='T751',status='EXECUTED_LIMITED_NOT_PROMOTED',backend='QEMU AArch64 + actual Vulkan lavapipe, not discrete GPU or Switch',summary=summary,repeat=dict(all_post_readbacks_identical=len(post),presents_identical=5),historical=dict(full_runs=6,RGBA=18,trace_comparison=hist['trace_comparison'],isolated_runs=iso['runs']),limits=['GPU DC frames2..4 do not all equal experimental CPU reference; unresolved, not assigned to rounding.','Pre-deblock pixels differ by at most one but zero tolerance is applied; not bit exact.','CPU reference lacks in-loop deblocking, so temporal prediction histories may differ. This is a hypothesis, not an explanation proved here.','AC coefficient vectors exist in prior published CPU reference; GPU encoded AC inputs and pixels are captured, but no independent GPU coefficient unpacker.','Single Bink clip and one historical fixture; not general LDS correctness. No other LDS path changed.','No production integration, NRO or FTP.'],rounding='CPU DC-only clip_u8((8*dc+32)>>6); experimental AC integer IDCT unchanged. Signed deltas reported exactly.',receipts={})
for name in ['build/compile.json','build/link.json','candidate/compile.json','candidate/link.json','historical-build/commands.json','baseline-run/command.json','candidate-run/command.json','repeat-run/command.json','historical/result.json','isolated/result.json']:
 p=o/name;result['receipts'][name]=dict(sha256=sha(p),data=json.loads(p.read_text()))
result['candidate_source_sha256']=sha(r/'tests/t748/candidate_barrier.cpp')
result['captured_post_hashes']={p.name:sha(p) for p in post}
(e/'comparison.json.gz').write_bytes(gzip.compress(json.dumps(comparison,separators=(',',':')).encode(),mtime=0));(e/'result.json').write_text(json.dumps(result,indent=2))
print(json.dumps(dict(status=result['status'],repeat=result['repeat'],historical_runs=6,isolated_runs=14),indent=2))
