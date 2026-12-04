"""Read a locally collected P42 with the exact T3130-integrated reader.
Usage: python scripts/t3141/read.py RUN_DIRECTORY E4_RECEIPT
"""
from pathlib import Path
import sys,json,hashlib,subprocess
root=Path(__file__).resolve().parents[2];out=Path('V:/masseffect/me1-sw2/out/t3141') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2/out/t3141');out.mkdir(exist_ok=True)
commit='2b4e97e22a7c13137de8ae206149a1fe40376708'
if len(sys.argv)!=3:raise SystemExit(__doc__)
run=Path(sys.argv[1]).resolve();receipt=Path(sys.argv[2]).resolve();assert run.is_dir() and receipt.is_file()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
git=['git'] if sys.platform=='win32' else ['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
reader=subprocess.check_output(git+['show',commit+':scripts/t3129/analyze.py']);scope={'__name__':'t3130_reader'};exec(compile(reader.decode('utf-8-sig'),'pinned-t3130','exec'),scope)
data=scope['run'](run);(out/'analysis.json').write_text(json.dumps(data,indent=2)+'\n')
lines=['P42 '+data['status'],'Collection receipt: '+str(receipt)+' SHA256 '+sha(receipt),'Frame IDs are capture-local; manual postmark attribution requires collection/session evidence.']
for c in data['captures']:
 lines.append('Capture '+c['file']+' SHA256 '+c['sha256'])
 lines.append('Losses: '+str(c['loss'])+'; partial/open/invalid intervals: '+str(len(c['issues']))+'; cross-frame intervals: '+str(len(c['cross_frame_intervals'])))
 for t in c['tickets']:lines.append('Ticket %s: CPU_ns=%s resumed_wall_ns=%s latency_ns=%s frames=%s..%s complete=%s'%(t['ticket'],t['cpu_ns'],t['wall_ns'],t['latency_ns'],t['first_frame'],t['last_frame'],t['complete']))
 for f in c['frames']:
  lines.append('Frame %s: CPU_ns=%s wall_ns=%s complete=%s'%(f['frame'],f['cpu_ns'],f['wall_ns'],f['complete']))
  for t in f['by_ticket']:lines.append('  Ticket %s: known_CPU_ns=%s known_wall_ns=%s'%(t['ticket'],t['known_cpu_ns'],t['known_wall_ns']))
 for x in c['cross_frame_intervals']:lines.append('Cross-frame (counted once, unsplit): '+json.dumps(x))
 for x in c['issues']:lines.append('Partial/error: '+json.dumps(x))
(out/'summary.txt').write_text('\n'.join(lines)+'\n');(out/'receipt.json').write_text(json.dumps(dict(task='T3141',reader_commit=commit,reader_sha256=hashlib.sha256(reader).hexdigest(),run=str(run),collection_receipt=str(receipt),collection_receipt_sha256=sha(receipt),analysis_sha256=sha(out/'analysis.json'),status=data['status']),indent=2));print('\n'.join(lines))
