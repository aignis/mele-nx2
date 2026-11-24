"""Validate known real image, pipeline, recent-clean and VMA physical-release cases."""
from pathlib import Path
import sys,json,struct,subprocess,hashlib,re
p=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]);sys.path.insert(0,str(p/'tools'))
from read_gc_trace import iter_trace
from decode_gc_coverage import decode
r=subprocess.run([sys.executable,str(p/'scripts/t8_gc_lru_stop_verify.py'),str(root)],text=True,capture_output=True)
(root/'lru-verify.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr+r.stdout
rows=list(iter_trace(root/'normal/trace.bin'));events=sorted([r for r in rows if 'kind'in r and 'status'not in r],key=lambda r:r['seq'])
by={}
for r in events:
 data=decode(r)
 if data is not None:
  item=dict(seq=r['seq'],observed_submit=r['submit'],**data);by.setdefault(r['kind'],[]).append(item)
# BDA cache-buffer allocations are VMA-forced dedicated; the producer observes it.
creates=[struct.unpack('<IQQIHBB',r['payload']) for r in events if r['kind']==2]
assert creates and all(c[-2]==1 for c in creates)
# Physical release is emitted after BUFFER_DESTROY, which now follows slot erase.
phys=by[16];gc=[e for e in phys if e['cause']==0]
assert len(gc)==2 and all(e['gc_id']==1 for e in gc)
assert sum(e['allocation_bytes'] for e in gc)==98304
for e in phys:
 matches=[r for r in events if r['kind']==3 and struct.unpack('<IQ',r['payload'][:12])==(e['id'],e['generation'])]
 assert len(matches)==1 and matches[0]['seq']<e['seq']
 assert e['allocation_bytes']>0 and e['block_bytes']>=e['allocation_bytes']
# Known 128x128 RGBA image allocated and actually freed following image GC.
image=next(e for e in by[17] if e['width']==128 and e['height']==128 and e['format']==37)
freed=next(e for e in by[18] if e['image']==image['image'] and e['allocation']==image['allocation'])
assert freed['seq']>image['seq'] and freed['allocation_bytes']==image['allocation_bytes']>=65536
states=[e for e in by[19] if e['image']==image['image']]
assert any(e['phase']==0 for e in states) and any(e['phase']==5 and e['roles']&4 for e in states)
decision=next(e for e in states if e['phase']==4 and e['cause']==0)
retire=next(e for e in states if e['phase']==1)
assert decision['seq']<retire['seq']<freed['seq']
assert all(e['guest_bytes']==65536 for e in states)
# Actual pipeline constructors and productive BindResources exposure, both flags.
pipe_create=[e for e in by[20] if e['phase']==0 and e['compute']==1]
assert {e['uses_dma'] for e in pipe_create} >= {0,1}
exposure_end=[e for e in by[21] if e['phase']==1]
negative=next(e for e in exposure_end if e['uses_dma']==0)
positive=next(e for e in exposure_end if e['uses_dma']==1)
assert negative['ranges']==negative['requested_bytes']==0
assert positive['ranges']>0 and positive['requested_bytes']==0x2000000
marked=[e for e in by[23] if e['exposure']==positive['exposure']]
assert len(marked)==1 and marked[0]['pipeline']==positive['pipeline'] and marked[0]['bytes']==65536 and marked[0]['first']==1
for c in pipe_create:
 assert any(e['phase']==2 and e['pipeline']==c['pipeline'] and e['seq']>c['seq'] for e in by[20])
# Real clean recent state comes from the independent submit-32 dry scan.
recent=next(e for e in by[22] if e['sample_submit']==32)
assert recent['threshold']==32
assert [recent[k] for k in ['bytes_0_31','bytes_32_79','bytes_80_159','bytes_160_319','bytes_320_plus']]==[65536,0,0,0,0]
assert recent['count_0_31']==1
result=dict(pass_test=True,cached_dedicated_buffers=len(creates),gc_physical_allocation_bytes=sum(e['allocation_bytes'] for e in gc),gc_physical_releases=gc,image_allocate=image,image_release=freed,image_gc_decision=decision,texture_retire=retire,pipeline_creates=pipe_create,dma_exposure=positive,non_dma_exposure=negative,exposed_buffers=marked,clean_recent_submit32=recent,trace_sha256=hashlib.sha256((root/'normal/trace.bin').read_bytes()).hexdigest())
(root/'coverage-verify.json').write_text(json.dumps(result,indent=2)+'\n')
(root/'coverage-decoded.json').write_text(json.dumps(by,indent=2)+'\n');print(json.dumps(result,indent=2))
