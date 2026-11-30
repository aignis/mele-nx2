"""Seal final116 for E2 composition; decoder hook deferred by T1327."""
import argparse,json,shutil,subprocess,difflib
from pathlib import Path
from build import BASE,HERE,PREFIX,EXPECTED,sha
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--checks',type=Path,required=True);ap.add_argument('--controls',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--commit',required=True);a=ap.parse_args()
 o=a.out.resolve();o.mkdir(parents=True,exist_ok=False);native=json.loads((a.stage/'native-receipt.json').read_text())
 assert native['base_archive_sha256']==EXPECTED and sha(a.stage/'libshadps4_videocore_sw2.a')==native['archive_sha256']
 assert native['file_close_hook']['dump'] is False
 assert 'PASS actual file-close hook' in (a.stage/'hook-check.log').read_text()
 for p in [a.checks,a.controls]:assert json.loads((p/'receipt.json').read_text())['status']=='PASS'
 # All unchanged members must match sealed115 byte for byte.
 unchanged=[];changed=[]
 for m in subprocess.check_output([PREFIX+'ar','t',str(BASE/'libshadps4_videocore_sw2.a')],text=True).splitlines():
  old=subprocess.check_output([PREFIX+'ar','p',str(BASE/'libshadps4_videocore_sw2.a'),m]);new=subprocess.check_output([PREFIX+'ar','p',str(a.stage/'libshadps4_videocore_sw2.a'),m]);(unchanged if old==new else changed).append(m)
 assert sorted(changed)==sorted(r['member'] for r in native['objects'])
 for n in ['libshadps4_videocore_sw2.a','native-receipt.json']:shutil.copyfile(a.stage/n,o/n)
 shutil.copytree(a.stage/'source',o/'source')
 #116 captures the natural crash: never inherit115's A+B ON bank preset.
 cfg=o/'configs'/'off';cfg.mkdir(parents=True)
 for name in ['me1-115-a.cfg','me1-115-b.cfg','me1-imported-snapshot.cfg']:(cfg/name).write_bytes(b'0\n')
 shutil.copytree(HERE,o/'recipe',ignore=shutil.ignore_patterns('__pycache__'))
 shutil.copytree(a.controls,o/'controls',ignore=shutil.ignore_patterns('*.o','*.d'))
 shutil.copyfile(a.checks/'receipt.json',o/'checks-receipt.json')
 shutil.copyfile(BASE/'compose-recipe.json',o/'reference115-compose-recipe.json')
 controls={r['member']:r for r in json.loads((a.controls/'receipt.json').read_text())['objects']}
 delta=[];(o/'base-source').mkdir()
 for r in native['objects']:
  assert sha(a.stage/r['member'])==r['object_sha256'];shutil.copyfile(a.stage/r['member'],o/r['member'])
  c=r['command'];name=Path(c[c.index('-c')+1]).name;old=BASE/'source'/name
  if not old.exists():
   control=controls[r['member']];old=Path(control['source']);assert sha(old)==control['source_sha256']
  shutil.copyfile(old,o/'base-source'/name)
  delta.extend(difflib.unified_diff(old.read_text().splitlines(True),(o/'source'/name).read_text().splitlines(True),fromfile='a/'+name,tofile='b/'+name))
 (o/'source-delta-from115.patch').write_text(''.join(delta))
 shutil.copyfile(a.stage/'base-t8_oom_diag.cpp',o/'base-source/t8_oom_diag.cpp')
 with (o/'source-delta-from115.patch').open('a') as patchfile:
  patchfile.write(''.join(difflib.unified_diff((a.stage/'base-t8_oom_diag.cpp').read_text().splitlines(True),(o/'source/t8_oom_diag.cpp').read_text().splitlines(True),fromfile='a/t8_oom_diag.cpp',tofile='b/t8_oom_diag.cpp')))
 for name in ['hook-check.cpp','hook-check.log']:shutil.copyfile(a.stage/name,o/name)
 evidence=Path('/mnt/v/masseffect/me1-sw2/out/run115-analysis/runs/efabf0ab0808cdae931f1ef4d287d9a1/t8-fatal.log')
 import re
 tail=[l for l in evidence.read_text(errors='replace').splitlines() if 'T33_SUBMIT' in l]
 stamps=[int(re.search(r'tick_ms=(\d+)',l)[1]) for l in tail]
 counts=[int(re.search(r'dispatches=(\d+)',l)[1]) for l in tail]
 ordered=sorted(tail,key=lambda l:int(re.search(r' seq=(\d+)',l)[1]))
 sequences=[int(re.search(r' seq=(\d+)',l)[1]) for l in ordered]
 interior=sum(int(re.search(r'dispatches=(\d+)',l)[1]) for l in ordered[1:])
 span=max(stamps)-min(stamps)
 coverage=dict(status='NOT ACCREDITED: CANNOT ESTABLISH >=2 SECONDS IN LOADER2; WARN BEFORE ANY UPLOAD',dispatch_capacity=512,
  seconds=None,formula='512 / measured_dispatches_per_second; 2 seconds requires <=256 dispatches/second on average, without bursts exceeding capacity',
  evidence=str(evidence),evidence_sha256=sha(evidence),tail_rows=len(tail),tail_span_ms=max(stamps)-min(stamps),reported_dispatch_counts=sorted(set(counts)),
  observed_tail=dict(sequences=[min(sequences),max(sequences)],continuous=all(y==x+1 for x,y in zip(sequences,sequences[1:])),dispatches_excluding_first_boundary=interior,span_ms=span,mean_recorded_dispatches_per_second=interior*1000/span,equivalent_512_seconds_at_tail_mean=512*span/(1000*interior)),
  limits='Observed tail mean implies about 0.251 seconds per 512, not an exact ring duration. Per-submit counters represent CPU recording, not GPU execution. First submit counter is excluded because its preceding timestamp is unavailable. Tail is not independently localized to loader2, and bursts can shorten coverage. FPS is not used. Need actual dispatch timestamps over a known loader2 interval; >=2 seconds NOT accredited.')
 (o/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
 recipe=dict(task='T1327 (caja negra ligera)',candidate=116,commit=a.commit,status='FINAL JOINT PAYLOAD FOR E2 COMPOSITION; SINGLE REVIEW AND PERFORMANCE/SD VALIDATION PENDING',
  archive='libshadps4_videocore_sw2.a',archive_sha256=native['archive_sha256'],base115_archive_sha256=EXPECTED,changed=changed,unchanged=unchanged,
  reference='reference115-compose-recipe.json',config='REQUIRED116: configs/off; A=0 B=0 copy=0, independent and frozen; replace all three console files on delivery, restart and verify actual logs with recipe/activation.py --run; no D; robustness2 and liverpool members byte-identical to sealed115',
  hooks=['Rasterizer::DispatchDirect before vkCmdDispatch','Rasterizer::DispatchIndirect before vkCmdDispatchIndirect','Scheduler submit DeviceLost','MasterSemaphore wait/counter DeviceLost','UniqueBuffer creation/destruction, imported Buffer creation, StreamBuffer successful Map, BufferCache retirement/destruction','UniqueImage creation/destruction, ImageView creation/destruction, TextureCache retirement'],
  file_close_hook=native['file_close_hook'],decoder_hook='DEFERRED by T1327. No decoder/playback close claim; FIOS event is file close only, with no dump.',
  coverage=coverage,
  composition=['Use integration/me1 producer and exact115 runtime/link flags; replace whole videocore library with this sealed archive, not loose candidate objects.',
   'Clean run-link into a new directory; receipt must identify whole archive hash, ELF/map/NRO, check_nro and effective source hook.',
   'Install ALL THREE configs/off files on delivery and verify their contents; restart and run recipe/activation.py --run on collected116 logs.',
   'Before any upload explicitly disclose that 512 dispatches have NO accredited two-second loader2 coverage. Do not infer rate from FPS.',
   'Preserve115 and its package; no CPU/LTO/profiler changes. Required bank >=25 FPS through loader2/cartela remains pending.'],
  capture=dict(rows=512,event_rows=512,max_bindings=256,push_bytes=256,format='header text + ring header <4Q> + records <kind Q,size Q,payload> + footer <kind|0x80000000,0,busy,dropped>',
   dispatch_flags={'1':'binding capacity exceeded','2':'resource generation unknown or parent generation mismatch','4':'registry busy during last-use update','8':'shader BDA page table: dynamic pointees not captured','16':'push data exceeds fixed storage'},
   events={'1':'create generation','2':'retire','3':'destroy','4':'arena range acquired/reused','5':'buffer device address','6':'Bink file close; kind4, FIOS handle+1, generation per observed open; no dump; NOT decoder close'},
   event_flags={'1':'current/completed are cached last captured dispatch ticks, not contemporaneous scheduler query','2':'resource generation unavailable'},
   limits=['256 resource descriptors; overflow explicitly incomplete, not a claimed hardware maximum','Registry 16384 slots, probe bound 64; misses counted, no guessed identity','BDA records page-table descriptor and registered buffer GPU addresses, not dynamic pointees','No guest heap lifetime hooks; events represent effective host resources','Image view base mip/layer and counts packed in resource.offset/extent; parent generation retained','Busy slots skipped; headers/footers and serial gaps expose dropped rows','CPU recording data does not establish GPU execution or completion']),
  tests='checks-receipt.json; actual headers, host ASan/UBSan, wraparound, concurrent publishers/readers, immutable descriptor copies, zero dispatch allocations and writes, fsync and SIGKILL persistence',
  pending=['single review of whole delta and final integration/me1 clean link','Horizon SD and cost/performance >=25 FPS through loader2/cartela','accredit actual loader2 time covered by512 dispatches'])
 (o/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
 from activation import prepare
 prepare(o/'activation',a.stage/'source')
 manifest={str(p.relative_to(o)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(o.rglob('*')) if p.is_file()}
 (o/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');assert all(sha(o/k)==v['sha256'] for k,v in manifest.items())
 print('PASS final116 package',len(manifest),'files',len(changed),'changed',len(unchanged),'unchanged',native['archive_sha256'])
if __name__=='__main__':main()
