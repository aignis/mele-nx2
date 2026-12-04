import json,subprocess,time,os,datetime,msvcrt
from pathlib import Path
repo=Path(__file__).resolve().parents[2];root=Path('V:/masseffect/me1-sw2');out=root/'out/t3246';tool=repo/'tools/sw2_ftp';build='6d00ead4a844989a73ea90b9cd00a6d9';old={'9cad78c3ab51126618e11bc593de4f4b'}
lock=(out/'monitor.lock').open('a+b');lock.write(b'0');lock.flush();lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
def call(args,label):
 p=subprocess.run(['python',str(tool)]+args,cwd=root,capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);return p.returncode
def state(status,**kw):
 r=dict(task='T3246',pid=os.getpid(),status=status,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),configuration_unchanged=True,**kw);(out/'state.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
state('MONITORING_NEW_CONTROL_SESSION',preserved_existing=list(old));i=0
while not (out/'STOP').exists():
 i+=1
 if call(['ls-batch','/me1/runs','--receipt',str(out/'parent.json')],'parent'):state('PARENT_ERROR_STOPPED');break
 parent=json.loads((out/'parent.json').read_text())
 if build in parent['directories'][0]['entries']:
  if call(['ls-batch','/me1/runs/'+build,'--receipt',str(out/'children.json')],'children'):state('CHILD_ERROR_STOPPED');break
  runs=set(json.loads((out/'children.json').read_text())['directories'][0]['entries'])-old
  for run in sorted(runs):
   remote='/me1/runs/'+build+'/'+run;meta=out/('metadata-'+str(i)+'-'+run)
   call(['read-batch','--file',remote+'/session.partial','--output',str(meta)],'metadata')
   f=meta/'files/0/session.partial'
   if not f.exists():state('METADATA_UNAVAILABLE_STOPPED',run=run);raise SystemExit(3)
   text=f.read_text(errors='replace')
   if 'RUN_END' not in text:state('WAITING_CONTROL_CLOSE',run=run);continue
   if 'build='+build not in text or 'run='+run not in text:state('IDENTITY_MISMATCH_STOPPED',run=run);raise SystemExit(3)
   if call(['get','/me1/runs',str(out/'collection'),'--build',build,'--session',run,'--archive','--finished'],'collect'):state('COLLECTION_FAILED',run=run);raise SystemExit(3)
   manifest=json.loads((out/'collection/manifest.sha256.json').read_text());assert manifest['complete'] and all(a['complete'] for a in manifest['archives'])
   if call(['probe-profile','--off-action','check','--run','t3143','--output',str(root/'out/t3244/off')],'t3143-off'):state('OFF_CHECK_FAILED',run=run);raise SystemExit(3)
   state('CONTROL_COLLECTED_ARCHIVED_T3143_READY',run=run,manifest=str(out/'collection/manifest.sha256.json'));raise SystemExit(0)
 state('MONITORING_NEW_CONTROL_SESSION',attempt=i,preserved_existing=list(old))
 for _ in range(60):
  if (out/'STOP').exists():break
  time.sleep(1)
