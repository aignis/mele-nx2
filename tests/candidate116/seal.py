"""Seal a preserved, explicitly incomplete116 package. Never compose/deploy it."""
import argparse,json,shutil,subprocess,difflib
from pathlib import Path
from build import BASE,HERE,PREFIX,EXPECTED,sha
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--checks',type=Path,required=True);ap.add_argument('--controls',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--commit',required=True);a=ap.parse_args()
 o=a.out.resolve();o.mkdir(parents=True,exist_ok=False);native=json.loads((a.stage/'native-receipt.json').read_text())
 assert native['base_archive_sha256']==EXPECTED and sha(a.stage/'libshadps4_videocore_sw2.a')==native['archive_sha256']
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
 recipe=dict(task='T1320 (caja negra ligera)',candidate=116,commit=a.commit,status='BLOCKED: REAL BINK PLAYBACK CLOSE HOOK UNRESOLVED; DO NOT COMPOSE OR DEPLOY',
  archive='libshadps4_videocore_sw2.a',archive_sha256=native['archive_sha256'],base115_archive_sha256=EXPECTED,changed=changed,unchanged=unchanged,
  reference='reference115-compose-recipe.json',config='REQUIRED116: configs/off; A=0 B=0 copy=0, independent and frozen; replace all three console files on delivery, restart and verify actual logs with recipe/activation.py --run; no D; robustness2 and liverpool members byte-identical to sealed115',
  hooks=['Rasterizer::DispatchDirect before vkCmdDispatch','Rasterizer::DispatchIndirect before vkCmdDispatchIndirect','Scheduler submit DeviceLost','MasterSemaphore wait/counter DeviceLost','UniqueBuffer creation/destruction, imported Buffer creation, StreamBuffer successful Map, BufferCache retirement/destruction','UniqueImage creation/destruction, ImageView creation/destruction, TextureCache retirement'],
  missing_hook='fios_hclose -> t537_bink_handle(h,0) found in corrected111 producer; this is file lifetime, NOT established decoder/playback close. No surrogate playback hook installed.',
  capture=dict(rows=512,event_rows=512,max_bindings=256,push_bytes=256,format='header text + ring header <4Q> + records <kind Q,size Q,payload> + footer <kind|0x80000000,0,busy,dropped>',
   dispatch_flags={'1':'binding capacity exceeded','2':'resource generation unknown or parent generation mismatch','4':'registry busy during last-use update','8':'shader BDA page table: dynamic pointees not captured','16':'push data exceeds fixed storage'},
   events={'1':'create generation','2':'retire','3':'destroy','4':'arena range acquired/reused','5':'buffer device address'},
   event_flags={'1':'current/completed are cached last captured dispatch ticks, not contemporaneous scheduler query','2':'resource generation unavailable'},
   limits=['256 resource descriptors; overflow explicitly incomplete, not a claimed hardware maximum','Registry 16384 slots, probe bound 64; misses counted, no guessed identity','BDA records page-table descriptor and registered buffer GPU addresses, not dynamic pointees','No guest heap lifetime hooks; events represent effective host resources','Image view base mip/layer and counts packed in resource.offset/extent; parent generation retained','Busy slots skipped; headers/footers and serial gaps expose dropped rows','CPU recording data does not establish GPU execution or completion']),
  tests='checks-receipt.json; actual headers, host ASan/UBSan, wraparound, concurrent publishers/readers, immutable descriptor copies, zero dispatch allocations and writes, fsync and SIGKILL persistence',
  pending=['resolve and instrument real Bink close with actual producer source','single review of whole delta and final integration/me1 clean link','Horizon SD and cost/performance >=25 FPS through loader2/cartela'])
 (o/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
 manifest={str(p.relative_to(o)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(o.rglob('*')) if p.is_file()}
 (o/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');assert all(sha(o/k)==v['sha256'] for k,v in manifest.items())
 print('PASS preserved blocked116 package',len(manifest),'files',len(changed),'changed',len(unchanged),'unchanged',native['archive_sha256'])
if __name__=='__main__':main()
