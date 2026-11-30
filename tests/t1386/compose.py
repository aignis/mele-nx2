from pathlib import Path
import json,hashlib,subprocess,shutil,os
R=Path('/home/icasula/e2-t1386-compose120');O=Path('/mnt/v/masseffect/me1-sw2/out/t1386-compose120');B=O.parent/'t1373-compose119';S=O.parent/'t1385-backing-final';W=Path('/home/icasula/e2-t1373-compose119');N='120-memory-probe-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
 return h.hexdigest()
def write(n,d): (O/n).write_text(json.dumps(d,indent=2)+'\n')
def members(p):
 data=p.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;names={};table=b''
 while pos<len(data):
  head=data[pos:pos+60];assert head[58:]==b'`\n';length=int(head[48:58]);name=head[:16].decode().strip();body=data[pos+60:pos+60+length];pos+=60+length+(length%2)
  if name=='//':table=body;continue
  if name=='/':continue
  if name.startswith('/') and name[1:].isdigit():name=table[int(name[1:]):].split(b'/\n')[0].decode()
  else:name=name.rstrip('/')
  assert name not in names;names[name]=hashlib.sha256(body).hexdigest()
 return names





O.mkdir(exist_ok=True);P=O/'candidate-inputs'
assert sha(S/'libshadps4_videocore_sw2.a')=='473eb8aebcf02f7de98264cf7e400e17ef223dcb48742beabb18b45ae1784595'
assert sha(B/'driver/lib/libouncevk.a')=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
shutil.copytree(S,P,dirs_exist_ok=True)
recipe=json.loads((P/'compose-recipe.json').read_text());a=members(B/'candidate-inputs/libshadps4_videocore_sw2.a');c=members(P/'libshadps4_videocore_sw2.a');changed=sorted(k for k in a if a[k]!=c[k]);assert a.keys()==c.keys();assert changed==sorted(x['member'] for x in recipe['objects']);assert len(a)-len(changed)==184
for x in recipe['objects']:assert sha(P/x['member'])==x['object_sha256']==c[x['member']]
for path,h in recipe['driver_files'].items():assert sha(path)==h,path
shutil.copytree(B/'driver',O/'driver',dirs_exist_ok=True);shutil.copytree(P/'configs',O/'configs',dirs_exist_ok=True)
for mode in ['off','on']:
 for f in (O/'configs'/mode).glob('*.cfg'):assert f.read_bytes()==(b'1\n' if mode=='on' and f.name=='me1-backing-probe.cfg' else b'0\n')
identity=json.loads((B/'identity-effective.json').read_text());D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
for f in (W/'runtime/switch/build-119-va-fixed-driver-ME1').iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==identity['runtime']
for k in ['archives','corpus']:
 for path,h in identity[k].items():assert sha(path)==h,path
(R/'out').mkdir(exist_ok=True)
for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).symlink_to(W/'out'/n,target_is_directory=True)
for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:shutil.copy2(W/n,R/n)
mf=R/'runtime/switch/Makefile.runtime-lift';mf.write_text(mf.read_text().replace(str(B/'driver'),str(O/'driver')))
identity['archives']={k.replace(str(B/'driver'),str(O/'driver')):v for k,v in identity['archives'].items()}
identity.update(archive_sha256=sha(P/'libshadps4_videocore_sw2.a'),recipe_sha256=sha(P/'compose-recipe.json'),reference119_sha256=sha(B/'119-va-fixed-driver-ME1.nro'),candidate_commit='T1385 final package',snapshot='NOT_USED',T1384='EXCLUDED',configs={str(f):dict(bytes=f.read_bytes().hex(),sha256=sha(f)) for f in (O/'configs').rglob('*.cfg')})
identity.pop('manifest_sha256',None)
write('archive-members.json',dict(base119=a,candidate=c,changed=changed,unchanged=184));write('identity-prepared.json',identity)
shutil.copy2(B/'reused-checks.json',O/'reused-checks.json')
prior=json.loads((B/'link-command.json').read_text());cmd=[s.replace('119-va-fixed-driver-ME1',N).replace(str(B/'candidate-inputs'),str(P)) for s in prior['command']]
write('link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch')))
print('PASS inputs, 2 changed/184 intact, runtime/corpus/driver unchanged',flush=True)
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=R/'runtime/switch',env=os.environ|prior['env'],stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
