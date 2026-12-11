"""Isolated N3.3 composition; structural validation only, R0/review/ISA pending."""
from pathlib import Path
import hashlib,json,subprocess,shutil,shlex,os,tempfile
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3439';O.mkdir(exist_ok=True);B=Path('/mnt/v/masseffect/build/t3439');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);return p.stdout
G=['git','--git-dir='+str(R/'.git')];C=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip()
d=load(R/'out/t2643/identity.json');closure=load(R/'out/t3376/objects.json');rows=[x for x in closure['objects'] if x['enabled']==1];assert len(rows)==13
oldarchive=R/'out/t2181-f2/libvideocore-f2.a';archive=O/'libvideocore-t3439.a';assert sha(oldarchive)==d['selected']['switch'][str(oldarchive)]
for p,h in d['selected']['switch'].items():assert sha(p)==h,p
proof=[];blobs={}
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256'];rec=load(row['receipt']);digest=rec.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rec,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256'] and '-DT3367_BLACKBOX_GUARD=1' in rec['command']
 assert not any(x.startswith(('-DT3363_','-DT3370_')) for x in rec['command'])
 for x in rec['sources']+rec['headers']:
  assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
  gp=x['git_path']
  if gp not in blobs:blobs[gp]=hashlib.sha256(subprocess.check_output(G+['show',closure['source_commit']+':'+gp])).hexdigest()
  assert blobs[gp]==x['sha256_before'],gp
 dis=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-drC',row['path']],row['member']+'.dis.txt')
 proof.append(dict(member=row['member'],guard_relocations=dis.count('R_AARCH64_CALL26\tlift_diag_enabled'),sha256=row['sha256']))
shutil.copyfile(oldarchive,archive)
with tempfile.TemporaryDirectory(prefix='t3439-') as td:
 for row in rows:shutil.copyfile(row['path'],Path(td)/row['member'])
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',archive,*[str(Path(td)/r['member'])for r in rows]],'archive.log')
members=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','t',archive],'archive-members.txt').splitlines();assert members==subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','t',str(oldarchive)],text=True).splitlines()
changed=[]
for m in members:
 a=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(oldarchive),m]);b=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),m])
 if a!=b:changed.append(m)
 if m in closure['consumer_closure']:assert hashlib.sha256(b).hexdigest()==next(r['sha256']for r in rows if r['member']==m)
assert set(changed)<=set(closure['consumer_closure'])
del d['selected']['switch'][str(oldarchive)];d['selected']['switch'][str(archive)]=sha(archive)
cmd=[str(archive)if x==str(oldarchive)else x for x in d['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
d.update(task='T3439',source_commit=C,compiled_source_commit=closure['source_commit'],commands={'switch':cmd},archive=dict(archive=str(archive),archive_sha256=sha(archive)),objects=rows,replacements={str(oldarchive):str(archive)})
(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],'link.log')
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3439').replace('T3158-T3232-ME1.nro','T3439-N3.3-BLACKBOX-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3439/compose.py')))
(O/'isolation.json').write_text(json.dumps(dict(commit=C,base='out/t2643/identity.json',base_sha256=sha(R/'out/t2643/identity.json'),changed_archive_members=changed,consumer_proof=proof,verified_blobs=len(blobs),limits=['R0 or approved alternative required','Review and ISA pending','No functional validation or gain claimed','Inherited base retained by hash; partial provenance']),indent=2))
