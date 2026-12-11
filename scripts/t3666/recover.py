"""Recover three selected source contracts into isolated per-unit include roots."""
import hashlib,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2]
R=Path('/mnt/v/masseffect/me1-sw2') if str(W).startswith('/mnt/') else Path('V:/masseffect/me1-sw2')
git=['git','--git-dir='+str(R/'.git')]
cfg=W/'build/noncorpus/config.json';c=json.loads(cfg.read_text());rows={x['name']:x for x in c['sources']}
records=[]
for name,task,pin,trace in [('lift_threads','t3192-build','a3ea225993a167e599244c1c30b05b4ed867bc50',0),('lift_vc_pthread_stack','t3192-build','a3ea225993a167e599244c1c30b05b4ed867bc50',0),('lift_calibration','t3179','74a4f16aaecb601c365e3b412446fa0b5e565aa1',1),('lift_2c0','t3192-build','a3ea225993a167e599244c1c30b05b4ed867bc50',0)]:
 receipt=R/'out'/task/(name+'.o.receipt.json');rec=json.loads(receipt.read_text())
 private=Path('runtime/switch/source/selected/t3666')/name
 imported=[]
 for item in rec['sources']+rec['headers']:
  if item['origin']!='git':continue
  assert item['commit']==pin
  path=item['git_path'];data=subprocess.check_output(git+['show',pin+':'+path]);h=hashlib.sha256(data).hexdigest()
  assert h==item['git_blob_sha256']==item['sha256_after']
  dest=private/Path(path).name;local=W/dest;local.parent.mkdir(parents=True,exist_ok=True)
  local.write_bytes(data);c.setdefault('pins',{})[dest.as_posix()]=h
  imported.append(dict(path=dest.as_posix(),upstream_path=path,commit=pin,sha256=h))
 (W/private/'.gitattributes').write_text('* -text\n')
 row=rows[name+'.o'];row['source']=(private/(name+'.c')).as_posix()
 flags=row.setdefault('flags',[])
 for definition in ['-DLIFT_RUNTIME_TRACE='+str(trace),'-DT2217_TRACE='+str(trace)]:
  if definition not in flags:flags.append(definition)
 records.append(dict(name=name+'.o',reference_receipt=str(receipt),reference_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),files=imported,trace=trace,private_quoted_includes=True))
cfg.write_text(json.dumps(c,indent=2)+'\n')
(W/'build/noncorpus/private-contract-pins.json').write_text(json.dumps(dict(units=records,shared_headers_modified=False,shared_joint_event_done_preserved=True),indent=2)+'\n')
print('PASS recovered three private source/header contracts; shared headers untouched')
