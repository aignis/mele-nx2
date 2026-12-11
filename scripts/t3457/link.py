"""Clean T3350 composition replacing only the nine definitive T3453 objects."""
import json,subprocess,hashlib,shutil,shlex,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3457';B=Path('/mnt/v/masseffect/build/t3457')
O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3457-acquisition'],text=True).strip()
d=load(R/'out/t3350/link-selection.json');base=json.loads(json.dumps(d));manifest=load(R/'out/t3453/objects.json');rows=manifest['objects'];assert len(rows)==9
assert sha(R/'out/t3350/final-objects.json')==manifest['reference_manifest']['sha256']
repl={};archive=O/'libvideocore-t3457.a';shutil.copyfile(d['archive']['archive'],archive)
for row in rows:
 assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256'];rec=load(row['receipt']);assert rec['object']['sha256']==row['sha256']
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
 if row['member']=='backend.cpp.o':
  subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),row['path']],check=True)
 else:
  old=[p for p in d['selected']['switch'] if Path(p).name==row['member']];assert len(old)==1,row['member'];repl[old[0]]=row['path']
repl[d['archive']['archive']]=str(archive)
for old,new in repl.items():del d['selected']['switch'][old];d['selected']['switch'][new]=sha(new)
assert len(repl)==9
backend=next(r for r in rows if r['member']=='backend.cpp.o');assert hashlib.sha256(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),'backend.cpp.o'])).hexdigest()==backend['sha256']
d['objects']=[x for x in d['objects']if x['member']not in {r['member']for r in rows}]+rows
d['source_commit']=C;d['reference']='T3350';d['definitive_manifest']=dict(path=str(R/'out/t3453/objects.json'),sha256=sha(R/'out/t3453/objects.json'));d['archive']=dict(archive=str(archive),archive_sha256=sha(archive))
cmd=[repl.get(a,a)for a in d['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd];d['commands']['switch']=cmd
for p,h in d['selected']['switch'].items():assert sha(p)==h,p
(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3457').replace('T3158-T3232-ME1.nro','T3457-JOINT-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3457/link.py')))
print('PASS exact nine replacements, no optional Blackbox addition')
