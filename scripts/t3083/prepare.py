"""Local-only T3017 queue. No FTP, no change to the Xbox pause."""
from pathlib import Path
import json,hashlib,sys,datetime,tomllib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3083';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
active_path=R/'out/t3025/active.json';before=active_path.read_bytes();active=json.loads(before)
assert active['state']=='PAUSED_UNTIL_USER_FINISHES_SESSION' and active['pid'] is None
root=active['namespace'];files=[]
shaders=json.loads((R/'out/t3067/receipt.json').read_text())
for entry in shaders['files']:
 p=Path(entry['path']);assert p.is_file() and p.stat().st_size==entry['size'] and sha(p)==entry['sha256']
 files.append(dict(local=str(p),remote=root+'/'+p.name,bytes=p.stat().st_size,sha256=entry['sha256'],kind='shader_package' if p.suffix=='.mesp' else 'shader_index',status='QUEUED_LOCAL_ONLY',on_sd=False))
nro=R/'out/t3044/masseffect-nx2.nro';receipt=json.loads((R/'out/t3044/receipt.json').read_text());expected=receipt['artifacts'][nro.name]
assert sha(nro)==expected['sha256']=='e92cadd2689add198e43722d38f802210a0d186717ec03675d5ab685976fc30a' and nro.stat().st_size==expected['bytes']
files.append(dict(local=str(nro),remote=root+'/masseffect-nx2.nro',bytes=nro.stat().st_size,sha256=expected['sha256'],kind='nro',status='QUEUED_LOCAL_ONLY',on_sd=False))
missing=[]
if len(sys.argv)>1:
 toml=Path(sys.argv[1]).resolve();data=toml.read_bytes();assert len(data)==20119 and sha(toml)=='cfd2aeac811a8598e81983b55952e61cf50fcff5b38584f9ff882810848b3f5d';parsed=tomllib.loads(data.decode('utf-8-sig'));assert parsed and toml.suffix=='.toml'
 files.append(dict(local=str(toml),remote=root+'/masseffect.toml',bytes=len(data),sha256=sha(toml),kind='russian_T3066_config',status='QUEUED_LOCAL_ONLY',on_sd=False))
else:missing=['Exact T3066 Russian TOML path not supplied or found; never substitute upstream defaults']
queue=dict(task='T3083',for_task='T3017',created=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='READY_LOCAL_WAIT_USER_SESSION_END' if not missing else 'PARTIAL_LOCAL_TOML_PATH_PENDING',files=files,bytes_local=sum(f['bytes'] for f in files),missing=missing,destination=root,game_root=active['game_root'],upload_order='After user confirms PS4 session ended: resume real game data by path/SIZE; publish shader package/index and Russian config, NRO last. Filler files last.',pause='PAUSED_UNTIL_USER_FINISHES_SESSION',FTP_started=False,gate='Explicit confirmation that PS4 joint session finished; elapsed time is not confirmation',game_checkpoint=active['receipt'],verification='Fresh local size and SHA against producer receipts; no remote existence/SIZE inferred',preservation='Use tools/sw2_ftp only; preserve previous files; SIZE verification on each published route; no concurrent connection')
(O/'queue.json').write_text(json.dumps(queue,indent=2));(O/'batch.json').write_text(json.dumps(dict(files=[{k:f[k] for k in ['local','remote','bytes','sha256']} for f in files],record_inventory=True,blocked=bool(missing),requires_user_session_end=True),indent=2))
assert active_path.read_bytes()==before
print(queue['status'],len(files),queue['bytes_local']);print([(f['remote'],f['bytes'],f['sha256'][:8]) for f in files])
