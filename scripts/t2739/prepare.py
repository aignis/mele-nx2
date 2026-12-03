"""Prepare local morning plan and exercise tools/sw2_ftp with a fake transport only."""
import argparse, contextlib, hashlib, importlib.machinery, importlib.util, io, json
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2]
P=Path('V:/masseffect/me1-sw2')
O=P/'out/t2739';O.mkdir(parents=True,exist_ok=True)
loader=importlib.machinery.SourceFileLoader('morning_ftp',str(R/'tools/sw2_ftp'))
spec=importlib.util.spec_from_loader(loader.name,loader);ftp=importlib.util.module_from_spec(spec);loader.exec_module(ftp)
def save(name,data): (O/name).write_text(json.dumps(data,indent=2)+'\n')
control=P/'out/t2643/F4-V1-T2592-ME1.nro'
sha=ftp.sha256_file(control)
assert sha=='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
entry=dict(local=str(control),remote='/switch/'+control.name,sha256=sha,bytes=control.stat().st_size)
save('upload.json',dict(files=[entry]))
# No FTP implementation: these doubles exercise the EXISTING client's operations.
class Fake:
 def __init__(self,files=None,bad_size=False):self.files=files or {};self.trace=[];self.bad_size=bad_size
 def cwd(self,path):pass
 def voidcmd(self,cmd):return '200'
 def storbinary(self,cmd,stream,blocksize):
  name=cmd.removeprefix('STOR ');h=hashlib.sha256();n=0
  while chunk:=stream.read(blocksize):h.update(chunk);n+=len(chunk)
  self.files[name]=n;self.trace.append(['STOR',n,h.hexdigest()])
 def size(self,path):self.trace.append(['SIZE',path]);v=self.files[path];return (len(v) if isinstance(v,bytes) else v)+int(self.bad_size)
 def rename(self,a,b):self.trace.extend([['RNFR',a],['RNTO',b]]);self.files[b]=self.files.pop(a)
 def retrbinary(self,cmd,callback):callback(self.files[cmd.removeprefix('RETR ')])
 def close(self):pass
with patch('socket.socket',side_effect=AssertionError('NETWORK_FORBIDDEN')):
 fake=Fake();args=ftp.build_parser().parse_args(['put-batch',str(O/'upload.json'),'--receipt',str(O/'dry-upload.json'),'--attempts','1'])
 with patch.object(ftp,'ftp_connect',return_value=fake) as connect:
  assert ftp.cmd_put_batch(args)==0;assert connect.call_count==1
 assert [x[0] for x in fake.trace]==['STOR','SIZE','RNFR','RNTO']
 dry=json.loads((O/'dry-upload.json').read_text());dry.update(dry_run=True,remote_modified=False,transport='FAKE_LOCAL_ONLY');save('dry-upload.json',dry)
 raw=b'enabled=0\n';digest=hashlib.sha256(raw).hexdigest();src='/me1/autobench.cfg';dst=src+'.saved-T2739'
 moves=[dict(source=src,destination=dst,bytes=len(raw),sha256=digest)]
 # Only synthetic manifests live here; none describe observed console state.
 save('synthetic-move.json',dict(moves=moves));f=Fake({src:raw})
 inv=lambda connection,d:[Path(k).name for k in connection.files if str(Path(k).parent).replace('\\','/')==d]
 args=ftp.build_parser().parse_args(['profile-move',str(O/'synthetic-move.json'),'--receipt',str(O/'synthetic-move-receipt.json')])
 with patch.object(ftp,'ftp_connect',return_value=f) as connect,patch.object(ftp,'list_entries',side_effect=inv):
  assert ftp.cmd_profile_move(args)==0 and connect.call_count==1
 save('synthetic-restore.json',dict(moves=[dict(moves[0],source=dst,destination=src)]));args.manifest=str(O/'synthetic-restore.json')
 with patch.object(ftp,'ftp_connect',return_value=f),patch.object(ftp,'list_entries',side_effect=inv):assert ftp.cmd_profile_move(args)==0
 assert f.files=={src:raw}
 for bad in (Fake({src:raw,dst:raw}),Fake({src:raw},bad_size=True)):
  args.manifest=str(O/'synthetic-move.json')
  with patch.object(ftp,'ftp_connect',return_value=bad),patch.object(ftp,'list_entries',side_effect=inv),contextlib.redirect_stderr(io.StringIO()):assert ftp.cmd_profile_move(args)==3
  assert not bad.trace or all(row[0]=='SIZE' for row in bad.trace)
plan=dict(task='T2739',status='LOCAL_DRY_RUN_ONLY',remote_modified=False,physical_chaining=False,
 order=[dict(slot=1,name='control T2592',status='ELIGIBLE',artifact=entry,gates='out/t2695/identity.json: T2643 QEMU/check_nro/ISA + reviewT2651/deliveryT2655; accepted #835/#841',profile='PERFORMANCE_OFF_ORIGINAL'),
 dict(slot=2,name='calibration T2734',status='PENDING_COMPOSITION_AND_NRO_GATES',nro=None,profile='CALIBRATION_ONLY',recipe='out/t2734/e2-recipe.json'),
 dict(slot=3,name='DRV0 T2715',status='PENDING_COMPOSITION_AND_NRO_GATES',nro=None,profile='DRV0_ONLY',recipe='out/t2715/composition.json'),
 dict(slot=4,name='timestamps T2731',status='PENDING_COMPOSITION_AND_NRO_GATES',nro=None,profile='TIMESTAMPS_ONLY',recipe='out/t2731/composition.json'),
 dict(slot=5,name='CP temporal T2736',status='PENDING_IMPLEMENTATION_COMPOSITION_AND_NRO_GATES',nro=None,profile='CP_CAPTURE_PENDING_CONTRACT')],
 upload=dict(tool='tools/sw2_ftp put-batch out/t2739/upload.json --receipt out/t2739/live-upload.json --attempts 1',connections_per_batch=1,verification='SIZE for every uploaded NRO, no NRO RETR',endpoint='192.168.1.36:5000; on connection failure record exact error, retry explicit --port1337; at most2 retries with5s wait',pace='PacedFTP every control command >=1s, including RNFR/RNTO',archival='NONE in this task; before real delivery reconcile active guide/SD inventory under #795, no invented inventory'),
 configuration=dict(snapshot_status='PENDING_MORNING_READ_NO_REMOTE_STATE_ASSUMED',
 snapshot_command='tools/sw2_ftp read-batch --file /me1/overlay.cfg --size /switch/F4-V1-T2592-ME1.nro --output out/t2739/morning-snapshot',
 snapshot_note='First ls-batch /me1 /switch in one batch to identify absent files, then read-batch only existing small configs. Preserve contents/hash and absence for overlay.cfg,autobench.cfg,calibration.enable,DRV0/timestamp markers; never guess current profile.',
 transition='Build profile-move manifests from verified snapshot bytes/hash; move existing mutually exclusive flags/configs to free .saved-T2739 names. Never overwrite backups. Stop on failure. Configuration changes occur only between completed runs.',
 profiles={'PERFORMANCE_OFF_ORIGINAL':'Fresh T2592; GFX_DIAG initial OFF, never L3+R3; Original1920x1080/clocks998/1007/3200. No calibration/autobench/DRV0/timestamp flags active. Preserve overlay.cfg before UI writes.',
 'CALIBRATION_ONLY':'Exact calibration.enable bytes T2717 CALIBRATION ONLY\\n; autobench.cfg MUST BE ABSENT, not enabled=0. Diagnostic OFF; manual mark; scene_ready unknown. Quarantine flag after completion.',
 'DRV0_ONLY':'Use exact marker content from approved standalone composition, not guessed. No calibration/autobench/timestamp marker. Not a performance sample.',
 'TIMESTAMPS_ONLY':'Use exact /switch/me1-gpu-timestamp.cfg marker from approved composition. No DRV0 interactive marker unless explicitly requested; watchdog<1min. Not a performance sample.',
 'CP_CAPTURE_PENDING_CONTRACT':'Do not enable until T2736 exact opt-in path/content and bounded capture settings are delivered; no invented configuration.'},
 restore='After each run quarantine its enabled flag via verified profile-move; restore Original/OFF performance profile before any control. At session end quarantine any newly written overlay.cfg, then reverse verified saved-profile moves with hash/SIZE, restoring original bytes AND original absences. No deletion. Keep all backups/evidence. Restoration remains pending until morning snapshot exists.'),
 protocol='Reuse out/t2695/guide.json and #833/#834: same save from initial menu, no camera movement; one mark, close overlay<5s;35-55/55-75/75-95s;close100s. One morning session, no nightly tests. Calibration/probes not FPS controls.',
 inclusion='Only entries with complete NRO,QEMU,check_nro,ISA,unique review and local hash/SIZE join upload.json; max5; pending slots do not delay control. Re-run preparation after approved composition; no automatic promotion by filename.')
save('session.json',plan)
save('receipt.json',dict(task='T2739',dry_run=True,remote_modified=False,eligible_nro=1,pending_nro=4,control=entry,checks=['local SHA256/size','real put-batch with fake transport: one connection + SIZE','profile quarantine/restore roundtrip','occupied backup and wrong SIZE reject before RNFR'],source_tool_sha256=ftp.sha256_file(R/'tools/sw2_ftp')))
print('PASS LOCAL_ONLY:1 eligible,4 pending; fake put/SIZE and reversible profiles;0 network connections')
