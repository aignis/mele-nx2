import fcntl,hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import space
base=Path('/home/icasula/e1-t929-hle-symmetric/out/t929/pair-delivery');out=ROOT/'out/t930';out.mkdir(exist_ok=False)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
identity=json.loads((base/'identity.json').read_text())
for row in identity['outputs']:
 label=row['label'];manifest=base/(label+'.json');assert sha(manifest)==row['manifest_sha256'];b=json.loads(manifest.read_text());assert sha(b['binary'])==row['binary_sha256']==b['binary_sha256'];assert sha(b['image'])==b['image_sha256']
 for obj in b['objects']:assert sha(obj['path'])==obj['sha256'],obj['path']
(out/'identity.json').write_bytes((base/'identity.json').read_bytes())
space();lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_','T907_','T911_'))};env['T899_BANK_FD']=str(lock.fileno())
for label in ['control','candidate']:
 space();cmd=[sys.executable,str(ROOT/'tests/t930/case.py'),'--build',str(base/(label+'.json')),'--out',str(out/label),'--runs','1']
 with (out/(label+'.log')).open('x') as log:rc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,env=env,pass_fds=(lock.fileno(),)).returncode
 print(label,rc,flush=True);space()
lock.close();print('ONE_PAIR_RETAINED',flush=True)
