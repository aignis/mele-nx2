"""Mutate copies of actual hosrun reports; no Horizon claim and no original changes."""
import argparse,hashlib,json,shutil
from pathlib import Path
from check_runtime_thread_sd_report import validate
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False);s=a.stage.resolve();m=json.loads((s/'build-manifest.json').read_text());build=m['build_id'];records=[]
for mode in ['fixed','quota']:
 src=Path(m['cases'][mode]['report']);positive=validate(src,build,mode=='quota');records.append({'case':mode+'-positive','status':positive['status'],'checks':positive['checks']})
 check2=next(line for line in (src/'report.txt').read_text().splitlines(keepends=True) if line.startswith('CHECK 2 '))
 mutations=[('missing-check','report.txt',lambda b:b.replace(check2.encode(),b'')),('check2-NUL','report.txt',lambda b:b.replace(check2.encode(),b'\x00'*len(check2.encode()))),('journal-disagrees','checks.log',lambda b:b.replace(b'PASS threadStart',b'PASS different-label')),('journal-missing-check','checks.log',lambda b:b.replace(check2.encode(),b'')),('owner-mismatch','checks.log',lambda b:b.replace(b'CHECKS_OWNER ui_tid=',b'CHECKS_OWNER ui_tid=0')),('build-mismatch','report.txt',lambda b:b.replace(build.encode(),b'wrong-build')),('run-mismatch','complete.txt',lambda b:b.replace(b'run=0',b'run=1')),('failed-check','report.txt',lambda b:b.replace(b'CHECK 2 PASS',b'CHECK 2 FAIL')),('truncated-report','report.txt',lambda b:b[:-1]),('truncated-journal','checks.log',lambda b:b[:-1]),('malformed-extra-check','report.txt',lambda b:b'CHECK invalid\n'+b)]
 for name in ['report.txt','checks.log','failures.txt','complete.txt']:mutations.append(('NUL-'+name,name,lambda b:b+b'\x00\n'))
 for name,target,mutate in mutations:
  d=o/(mode+'-'+name)/src.name;shutil.copytree(src,d);f=d/target;f.write_bytes(mutate(f.read_bytes()))
  try:validate(d,build,mode=='quota')
  except (ValueError,OSError) as e:records.append({'case':mode+'-'+name,'rejected':True,'reason':str(e)})
  else:raise AssertionError('accepted '+mode+' '+name)
 # Removing either independent evidence or closure must also fail.
 for missing in ['checks.log','complete.txt']:
  d=o/(mode+'-missing-'+missing)/src.name;shutil.copytree(src,d);(d/missing).unlink()
  try:validate(d,build,mode=='quota')
  except (ValueError,OSError) as e:records.append({'case':mode+'-missing-'+missing,'rejected':True,'reason':str(e)})
  else:raise AssertionError('missing evidence accepted')
(o/'results.json').write_text(json.dumps({'status':'PASS','scope':'synthetic mutations of hosrun files; not Horizon','build_id':build,'cases':records},indent=2)+'\n');print('DUAL_REPORT_CONTROLS_PASS',len(records))
