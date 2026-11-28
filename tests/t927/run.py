"""Execute frozen T926 once after explicit T927 authorization; no replacement."""
import fcntl,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import space
base=ROOT/'out/t926';out=ROOT/'out/t927';out.mkdir(exist_ok=False)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2))
frozen=json.loads((base/'frozen.json').read_text())
assert sha(base/'protocol.json')==frozen['protocol_sha256'];assert sha(base/'identity.json')==frozen['identity_sha256']
protocol=json.loads((base/'protocol.json').read_text());identity=json.loads((base/'identity.json').read_text())
for label in ['control','candidate']:
 manifest=base/(label+'.json');assert sha(manifest)==identity[label+'_manifest_sha256'];b=json.loads(manifest.read_text())
 assert sha(b['binary'])==b['binary_sha256'] and sha(b['image'])==b['image_sha256']
 for item in b['objects']+b['runtime_sources']:assert sha(item['path'])==item['sha256'],item['path']
assert sha('/usr/bin/qemu-aarch64-static')==identity['qemu_sha256']
for name in ['protocol.json','identity.json','frozen.json']: (out/name).write_bytes((base/name).read_bytes())
save(out/'authorization.json',dict(task='T927',authority='Orchestrator explicit order; T925 favorable, exclusive window released',frozen_files_unchanged=True))
space();bank=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(bank,fcntl.LOCK_EX|fcntl.LOCK_NB)
env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_','T907_','T911_'))};env['T899_BANK_FD']=str(bank.fileno())
results=[]
for pair,order in enumerate(protocol['pairs'],1):
 for pos,label in enumerate(order,1):
  space();variant='control' if label=='A' else 'candidate';target=out/f'pair-{pair}'/str(pos)
  cmd=[sys.executable,str(ROOT/'tests/t886/run72.py'),'--build',str(base/(variant+'.json')),'--out',str(target),'--runs','1']
  with (out/f'pair-{pair}-{pos}.log').open('x') as log:
   child=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,pass_fds=(bank.fileno(),));external=[]
   while child.poll() is None:
    for proc in Path('/proc').iterdir():
     if not proc.name.isdigit():continue
     try:
      parts=(proc/'cmdline').read_bytes().split(bytes([0]));exe=Path(os.fsdecode(parts[0])).name
      if len(parts)>1 and os.fsdecode(parts[1])=='/usr/share/unattended-upgrades/unattended-upgrade-shutdown':continue
      if 'objdump' not in exe and exe not in ['python','python3']:continue
      pid=int(proc.name);ancestor=pid;own=False
      for depth in range(20):
       if ancestor==os.getpid():own=True;break
       if ancestor<=1:break
       stat=Path(f'/proc/{ancestor}/stat').read_text().rsplit(')',1)[1].split();ancestor=int(stat[1])
      if not own:external.append(dict(pid=pid,exe=exe,command=[os.fsdecode(x) for x in parts if x],stat=(proc/'stat').read_text(),elapsed=time.monotonic()))
     except (OSError,ValueError,IndexError):pass
    time.sleep(.2)
   rc=child.wait()
  save(out/f'pair-{pair}-{pos}.external-conflicts.json',external)
  result=dict(pair=pair,position=pos,label=label,returncode=rc,path=str(target));results.append(result);save(out/'acquisition.json',results)
  if (target/'1/command.json').exists():assert json.loads((target/'1/command.json').read_text())==json.loads((base/(variant+'-command.json')).read_text())
  print(json.dumps(result),flush=True);space()
  if external:raise RuntimeError('External analysis detected; preserve attempt and stop bank')
bank.close();print('SIXTEEN_RUNS_RETAINED',flush=True)
