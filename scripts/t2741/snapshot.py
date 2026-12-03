"""One read-only batch, using tools/sw2_ftp exclusively; no NRO RETR."""
import datetime,hashlib,importlib.machinery,importlib.util,json
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2741/snapshot')
O.mkdir(parents=True,exist_ok=True)
loader=importlib.machinery.SourceFileLoader('snapshot_ftp',str(R/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);t=importlib.util.module_from_spec(spec);loader.exec_module(t)
report=dict(task='T2741',started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),complete=False,remote_modified=False,nro_downloaded=False,inventories={},configs=[],connections=0,revalidate_before_mutation=True)
def save(): (O/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
ftp=None
try:
 ftp=t.ftp_connect('192.168.1.36',5000,15);report['connections']=1;report['port']=ftp.port
 for directory in ('/switch','/me1'):
  entries=t.directory_entries(ftp,directory);report['inventories'][directory]=entries;save()
 control='/switch/F4-V1-T2592-ME1.nro';size=t.retry(lambda:t.ftp_size(ftp,control))
 report['control']=dict(remote=control,remote_size=size,expected_size=122683448,size_matches=size==122683448,expected_local_sha256='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632',note='Remote identity by name/SIZE only; no remote NRO hash claim')
 required={'/me1':{'overlay.cfg','autobench.cfg','calibration.enable'},'/switch':{'me1-drv0.cfg','me1-drv0-interactive.cfg','me1-gpu-timestamp.cfg'}}
 for directory,entries in report['inventories'].items():
  byname={e['name']:e for e in entries}
  names=required[directory]|{e['name'] for e in entries if not e['directory'] and e['name'].endswith(('.cfg','.enable','.flag'))}
  for name in sorted(names):
   path=directory+'/'+name;e=byname.get(name)
   if e is None:report['configs'].append(dict(remote=path,exists=False));continue
   if e['directory'] or e['bytes'] is None or e['bytes']>8192:raise ValueError('Config not a bounded small file: '+path)
   local=O/'configs'/directory.lstrip('/')/name
   rec=t.download_file(ftp,path,local,expected={'bytes':e['bytes']})
   assert local.exists() and local.stat().st_size==e['bytes'],rec
   report['configs'].append(dict(remote=path,exists=True,local=str(local),bytes=local.stat().st_size,sha256=t.sha256_file(local),transport=rec));save()
 report['complete']=bool(report['control']['size_matches'])
 if not report['complete']:report['error']='Control SIZE mismatch'
except Exception as exc:
 report['error']=f'{type(exc).__name__}: {exc}';print(report['error'])
finally:
 if ftp is not None:ftp.close()
 report['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
print(json.dumps({k:report.get(k) for k in ('complete','error','connections','port','control')},indent=2))
raise SystemExit(0 if report['complete'] else 3)
