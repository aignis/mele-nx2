"""Read-only source/design verification. No build, instrumentation or production edits.
Run from Windows: python scripts/t3603/assess.py --root V:/masseffect/me1-sw2
Upstream files are cached in out/t3603; immutable URLs are used on cache miss.
"""
import argparse, hashlib, json, subprocess, urllib.request
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--root',default='V:/masseffect/me1-sw2');a=ap.parse_args()
R=Path(a.root);O=R/'out/t3603';O.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
blob=lambda c,p:subprocess.check_output(['git','-C',str(R),'show',c+':'+p])
prior=read(R/'out/t3590/analysis.json');selection=(R/'out/t3557/F4/link-selection.json').read_bytes()
assert sha(selection)==prior['inputs']['selection_sha256']
assert sha((R/'out/t3587/comparison.json').read_bytes())==prior['inputs']['comparison_sha256']
sources={};evidence=[]
for s in prior['sources']:
 receipt=R/s['receipt'];assert sha(receipt.read_bytes())==s['receipt_sha256']
 b=blob(s['source_commit'],s['source_path']);assert sha(b)==s['source_sha256']
 obj=receipt.with_name(receipt.name.replace('.receipt.json',''))
 assert sha(obj.read_bytes())==s['object_sha256']
 sources[s['source_path']]=b.decode();evidence.append(s)
# Headers implementing ticket wait and root ownership; independent of checkout line endings.
for c,p in [('c9c22855','renderer/base133/base/video_core/amdgpu/liverpool.h'),('a4bee97e','renderer/base133/layers/01/t2004_owned_submit.h')]:
 b=blob(c,p);sources[p]=b.decode();evidence.append(dict(commit=c,path=p,sha256=sha(b),kind='supporting_blob'))
# New Blackbox composition retains exact historical backend source; not a new timing claim.
latest=read(R/'out/t3597/link-selection.json');current=latest['archive']['backend']
p=R/'out/t3493/backend.cpp.o.receipt.json';receipt=read(p)
assert sha(p.read_bytes())==current['receipt_sha256']
assert sha((R/'out/t3493/backend.cpp.o').read_bytes())==current['sha256']
backend_path='renderer/base133/layers/01/backend.cpp'
assert sha(blob(current['source_commit'],backend_path))==prior['sources'][0]['source_sha256']
for name in ['lift_videoout.o','lift_videocore_bridge.o','lift_render_job.o']:
 s=next(s for s in evidence if s.get('receipt','').endswith(name+'.receipt.json'))
 assert latest['selected']['switch']['/mnt/v/masseffect/me1-sw2/out/t2309-f3/'+name]==s['object_sha256']
# Reuse T3534 as archived human report; it did not provide a local artifact/commit.
t=R/'.relevo/trazas/60da2d00-2026-12-05T12-56-47.md'
lines=t.read_text(encoding='utf-8').splitlines()
i=next(i for i,l in enumerate(lines) if l.startswith('ESTADO: hecho (T3534).'))
report='\n'.join(lines[i:i+5]);assert '14361ffea3aee18da8d957cdcbb5ff23524e6527' in report
(O/'t3534-excerpt.txt').write_text(report,encoding='utf-8')
expected_upstream={'presenter': 'bb5a5e2942430f2350c4851a1dddbc2884037b0037e77004703a30c40982fc4b', 'up_liverpool': '4905d33ed592e79327930f1608b470e5a7a2be14db71cadd7ba9664889b71be3', 'up_header': '3aea24471c3091e4c2526b2936ffc4405a9a7139f450a3e16c13ad59f47d6f37', 'up_videoout': 'ca11ca9879f765793c4c15ea5db6f4fa85bb7897e009182201b9917b1e45fdf1'}
up=[];rev='14361ffea3aee18da8d957cdcbb5ff23524e6527'
for name,p in [('presenter','src/video_core/renderer_vulkan/vk_presenter.cpp'),('up_liverpool','src/video_core/amdgpu/liverpool.cpp'),('up_header','src/video_core/amdgpu/liverpool.h'),('up_videoout','src/core/libraries/videoout/driver.cpp')]:
 url=f'https://raw.githubusercontent.com/shadps4-emu/shadPS4/{rev}/{p}'
 cache=O/(name+'.txt')
 if not cache.exists():cache.write_bytes(urllib.request.urlopen(url).read())
 b=cache.read_bytes();assert sha(b)==expected_upstream[name];sources[p]=b.decode();up.append(dict(commit=rev,path=p,url=url,sha256=sha(b)))
# Index concrete functions/points; each hit is an immutable source citation, not runtime proof.
terms=['bridge_sink(', 'sink(&job', 'static uint64_t vo_flip(', 'lift_equeue_trigger_flip(handle',
 'WaitSubmitTicket(', 'WaitGpuIdle()', 'SendCommand(', 'ProcessCommands()', 'task.destroy()',
 'cp_submit_completed =', 'SubmitOwnedGfx(', 'void Wait(Gpu&', 'batch.owner=',
 'Presenter::PrepareFrame(', 'Presenter::Present(', 'Presenter::GetRenderFrame(',
 'frame->ready_tick =', 'info.AddWait(frame->ready_semaphore', 'waitForFences(frame->present_done',
 'VideoOutDriver::SubmitFlip(', 'VideoOutDriver::SubmitFlipInternal(', 'VideoOutDriver::Flip(',
 'VideoOutDriver::PresentThread(', 'void Liverpool::SubmitAsc(']
refs=[]
for p,s in sources.items():
 for n,l in enumerate(s.splitlines(),1):
  if any(t in l for t in terms):refs.append(dict(path=p,line=n,text=l.strip()))
comp=read(R/'out/t3587/comparison.json');P=Path(comp['sessions']['F4']['identity']['local'])
trace=P/'present-waits.jsonl';assert sha(trace.read_bytes())==prior['inputs']['trace_sha256']
rows=[json.loads(l) for l in trace.read_text().splitlines()];end=rows[-1]
assert end['frames']==610 and end['dropped']==0
assert sum(r.get('ticket_wait_ns',0) for r in rows[1:-1])==end['ticket_wait_ns']
design=read(Path(__file__).with_name('design.json'));bound=design['bound']
assert bound['ticket_wall_ns_total']==end['ticket_wait_ns']
assert abs(bound['upper_envelope_ms_per_presentation']-end['ticket_wait_ns']/610/1e6)<1e-10
out=dict(task='T3603',status='SOURCE_DESIGN_VERIFIED_NOT_IMPLEMENTED',design_sha256=sha(Path(__file__).with_name('design.json').read_bytes()),historical_sources=evidence,upstream=up,references=refs,t3534_report_line=i+1,t3534_report_sha256=sha(report.encode()),new_base_backend_exact_source=True,new_base_selection_sha256=sha((R/'out/t3597/link-selection.json').read_bytes()),trace_sha256=sha(trace.read_bytes()),bound=bound,limitations=['Read-only checks, not tests of proposed asynchronous implementation.','T3597 selection checked only for continuity of analyzed paths; no approval of its current diagnostic ABI or repaired CP.'])
(O/'analysis.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(O/'design.json').write_bytes(Path(__file__).with_name('design.json').read_bytes())
print('PASS source identities, T3534 excerpt, immutable upstream, Blackbox backend source continuity, exact ticket envelope')
print(f"ticket={end['ticket_wait_ns']/610/1e6:.7f} ms/presentation; main attribution and global saving unmeasured")
