"""Strict directed SD report validation; exit or completion marker alone is insufficient."""
import argparse,hashlib,json,re
from pathlib import Path
def validate(directory,build,quota=False):
 d=Path(directory)
 def read(name):
  data=(d/name).read_bytes()
  if b'\x00' in data:raise ValueError(name+' NUL at byte '+str(data.index(b'\x00')))
  text=data.decode('utf-8',errors='strict')
  if not text.endswith('\n'):raise ValueError(name+' truncated final line')
  return text
 report=read('report.txt');journal=read('checks.log');errors=read('failures.txt');complete=read('complete.txt')
 def one(pattern):
  rows=re.findall(pattern,report,re.M)
  if len(rows)!=1:raise ValueError('missing/duplicate record: '+pattern)
  return rows[0]
 one('^BUILD '+re.escape(build)+'$');one('^REPORT_VERSION 2$')
 mode='quota' if quota else 'yield';one('^MODE '+mode+'$')
 if any(line.startswith('CHECK') and not re.fullmatch(r'CHECK [0-9]+ (?:PASS|FAIL) .+',line) for line in report.splitlines()):raise ValueError('malformed CHECK record')
 records=re.findall(r'^CHECK (\d+) (PASS|FAIL) (.+)$',report,re.M)
 if [int(r[0]) for r in records]!=list(range(1,23)) or any(r[1]!='PASS' for r in records):raise ValueError('22 checks incomplete/failed')
 ui,rt=one(r'^RUNTIME_THREAD_CONTEXT checks=22 failures=0 fiber_visits=1 done=1 ui_tid=([0-9a-f]+) runtime_tid=([0-9a-f]+)$')
 if int(ui,16)==int(rt,16) or not int(ui,16) or not int(rt,16):raise ValueError('OS-thread identity')
 if quota:one(r'^QUOTA yields=1 returned=1$')
 if 'RUNTIME_THREAD_FAIL' in report or re.search(r'^CHECK \d+ FAIL',report,re.M):raise ValueError('concrete failure')
 summary='SUMMARY build='+build+' mode='+mode+' result=0'
 one('^'+re.escape(summary)+'$')
 if not report.rstrip().endswith(summary):raise ValueError('unclosed summary')
 journal_records=re.findall(r'^CHECK (\d+) (PASS|FAIL) (.+)$',journal,re.M)
 expected_header=f'BUILD {build}\nCHECKS_VERSION 1\nMODE {mode}\nCHECKS_OWNER ui_tid={ui}\n'
 expected_journal=expected_header+''.join(f'CHECK {n} {status} {label}\n' for n,status,label in records)+f'CHECKS_SUMMARY build={build} mode={mode} checks=22 result=0\n'
 if journal_records!=records or journal!=expected_journal:raise ValueError('CHECK journal/report disagreement or identity/owner mismatch')
 if errors!='FAILURE_SUMMARY build='+build+' result=0 io_errors=0 checks_closed=1\n':raise ValueError('failure report')
 run=int(d.name.rsplit('-',1)[1])
 if d.name!=build+'-'+str(run).zfill(4):raise ValueError('run directory identity')
 if complete!=f'COMPLETE build={build} run={run} result=0 reports_closed=1 checks_closed=1 io_errors=0\n':raise ValueError('closure/run mismatch')
 return {'status':'PASS','build_id':build,'mode':mode,'checks':22,'run':run,'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in d.iterdir() if f.is_file()}}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--build-id',required=True);p.add_argument('--quota',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args()
 try:
  result=validate(a.directory,a.build_id,a.quota)
  if a.out:a.out.write_text(json.dumps(result,indent=2)+'\n')
  print('COMPLETE_RUNTIME_THREAD_REPORT_PASS',a.build_id,result['mode'])
 except (ValueError,OSError) as e:p.exit(1,'INCOMPLETE_OR_FAILED: '+str(e)+'\n')
