"""Recover effective autonomous control contracts from sealed reference receipts."""
import hashlib,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2]
R=Path('/mnt/v/masseffect/me1-sw2')
git=['git','--git-dir='+str(R/'.git')]
cfg=W/'build/noncorpus/config.json';c=json.loads(cfg.read_text());rows={x['name']:x for x in c['sources']};records=[]
for task,name in [('t3179','lift_capture_context'),('t3264','lift_off_bench'),('t3216','lift_capture_exit'),('t3264','runtime_lift'),('t3556','lift_overlay')]:
 receipt=R/'out'/task/(name+'.o.receipt.json');rec=json.loads(receipt.read_text());private=Path('runtime/switch/source/selected/t3670')/name;files=[]
 for item in rec['sources']+rec['headers']:
  if item['origin']!='git':continue
  pin=item['commit'];path=item['git_path'];data=subprocess.check_output(git+['show',pin+':'+path]);h=hashlib.sha256(data).hexdigest()
  assert h==item['git_blob_sha256']==item['sha256_after']
  dest=private/Path(path).name;local=W/dest;local.parent.mkdir(parents=True,exist_ok=True);local.write_bytes(data);c.setdefault('pins',{})[dest.as_posix()]=h
  files.append(dict(path=dest.as_posix(),upstream_path=path,commit=pin,sha256=h))
 (W/private/'.gitattributes').write_text('* -text\n')
 row=rows[name+'.o'];row['source']=(private/(name+'.c')).as_posix()
 flags=row.setdefault('flags',[])
 flags[:]=[f for f in flags if not f.startswith(('-DLIFT_RUNTIME_TRACE=','-DT2217_TRACE='))]
 flags.extend(['-DLIFT_RUNTIME_TRACE=1','-DT2217_TRACE=1'])
 records.append(dict(name=name+'.o',reference_receipt=str(receipt),reference_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),files=files))
cfg.write_text(json.dumps(c,indent=2)+'\n')
(W/'build/noncorpus/autonomy-contract-pins.json').write_text(json.dumps(dict(units=records,shared_headers_modified=False),indent=2)+'\n')
print('PASS: three private autonomous control contracts recovered')

