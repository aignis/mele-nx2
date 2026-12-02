from pathlib import Path
import json,subprocess,hashlib,shlex,datetime
O=Path('V:/masseffect/me1-sw2/out/t1966-thor-1g-continuation');remote=(O/'game-attempt.launched').read_text().strip();adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
files=[(p,remote+'/savedata/'+p.relative_to(O/'device/savedata-after').as_posix()) for p in (O/'device/savedata-after').rglob('*') if p.is_file()]
files += [(O/'device/startup.log.gz',remote+'/startup.log.gz'),(O/'device/trap-guard.jsonl',remote+'/trap-guard.jsonl'),(O/'device/application-witness.jsonl',remote+'/application-witness.jsonl'),(O/'device/world-witness.jsonl',remote+'/world-witness.jsonl')]
files=[(local,r) for local,r in files if local.stat().st_size or local.name=='trap-guard.jsonl']
if (O/'device/normandy-stability.json').exists():files.append((O/'device/normandy-stability.json',remote+'/normandy-stability.json'))
p=subprocess.run([adb,'-s','ff1a3e43','shell','sha256sum '+' '.join(shlex.quote(r) for _,r in files)],capture_output=True,text=True,check=True,timeout=60)
actual={line.split(maxsplit=1)[1]:line.split()[0] for line in p.stdout.splitlines()};checks=[]
for local,r in files:
 digest=hashlib.sha256(local.read_bytes()).hexdigest();assert digest==actual[r]
 checks.append(dict(local=str(local),remote=r,bytes=local.stat().st_size,sha256=digest))
(O/'collection-verification.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_verified=True,files=checks),indent=2)+'\n');print('VERIFIED_REMOTE_LOCAL',len(checks))
