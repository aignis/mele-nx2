"""Use receipt-selected original exporter runs, no recompilation."""
import hashlib,json,subprocess
from pathlib import Path
import read as m
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3184';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];blob=subprocess.check_output(G+['show','bdb3e284:metadata/tasks/T3157/receipt.json']);receipt=json.loads(blob);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
reader_blob=subprocess.check_output(G+['show','bdb3e284:scripts/t3157/read.py'])
reader_hash_match=hashlib.sha256(reader_blob).hexdigest()==receipt['format']['reader_sha256']
assert hashlib.sha256(reader_blob.replace(b'\n',b'\r\n')).hexdigest()==receipt['format']['reader_sha256'], 'Receipt is CRLF variant of exact LF blob'
assert (W/'scripts/t3157/read.py').read_bytes().replace(b'\r\n',b'\n')==reader_blob
# Git checkout may have CRLF. Pin canonical blob separately if needed.
for name,h in receipt['evidence'].items():assert sha(R/'out/t3157'/name)==h,name
runs=[]
for row in receipt['runs']:
 files=sorted(Path(row['run']).rglob('*.breakdown.json'))
 if row['mode']=='writefail':
  runs.append(dict(mode='writefail',files=[str(p) for p in files],note='Writer failure run; not complete data'))
  continue
 r=m.run(row['run']);assert r['eligible']==(row['mode']=='complete'),r
 runs.append(dict(mode=row['mode'],**r))
complete=next(r for r in runs if r['mode']=='complete');c=complete['captures'][0]
assert len(c['tickets'])==3 and sum(t['packets'] for t in c['tickets'])==6
assert sum(t['draw_calls'] for t in c['tickets'])==6
assert sum(t['emitted_calls'] for t in c['tickets'])==sum(t['omitted_calls'] for t in c['tickets'])==3
assert c['total']==c['measured_delta']
(O/'result.json').write_text(json.dumps(dict(task='T3184',status='PASS_ORIGINAL_ROWS_READER_LF_CRLF_RECONCILED',reader_receipt_is_CRLF_variant=True,reader_hash_match=reader_hash_match,reader_git_sha256=hashlib.sha256(reader_blob).hexdigest(),reader_receipt_sha256=receipt['format']['reader_sha256'],producer_receipt_sha256=hashlib.sha256(blob).hexdigest(),runs=runs),indent=2)+'\n')
print(json.dumps(dict(status='PASS',tickets=c['tickets'],total=c['total'],unattributed=c['unattributed']),indent=2))



