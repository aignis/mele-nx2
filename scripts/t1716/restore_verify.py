import subprocess,hashlib,json,datetime,shutil
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');p=R/'out/cached-upload-on133/overlay-instructions.txt';expected='0c4381e8e5cd07f6cb232cb043208d019c84e49280d0f02c37b386900e6abe91'
b=subprocess.check_output(['wsl','-d','Ubuntu','--','git','-C','/home/icasula/e1-spin-fastpath/src','show','a8ac1e77460e585eaa366e808c062b12f6ff4787:out/cached-upload-on133/overlay-instructions.txt'])
assert len(b)==2872 and hashlib.sha256(b).hexdigest()==expected
backup=R/'out/136-profile-owner-upload/instructions-shared-before-t1716.txt'
if not backup.exists():backup.write_bytes(p.read_bytes())
p.write_bytes(b)
checks={}
for name in ['135-cached-upload-upload','136-profile-owner-upload']:
 receipt=R/'out'/name/'delivery-receipt.json';j=json.loads(receipt.read_text());text=R/j['instructions_path'];h=hashlib.sha256(text.read_bytes()).hexdigest();assert h==j['instructions_sha256'];checks[name]=dict(path=j['instructions_path'],sha256=h,bytes=text.stat().st_size,status='PASS')
(R/'out/136-profile-owner-upload/instructions-correction.json').write_text(json.dumps(dict(task='T1716 (instrucciones separadas)',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_commit='a8ac1e77460e585eaa366e808c062b12f6ff4787',checks=checks,free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']}),indent=2)+'\n')
print(json.dumps(checks,indent=2))
