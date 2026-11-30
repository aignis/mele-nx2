from pathlib import Path
import json,hashlib,subprocess,shutil,os
R=Path('/home/icasula/e2-t1361-compose117');O=Path('/mnt/v/masseffect/me1-sw2/out/t1361-compose117');B=O.parent/'t1346-compose116';P=O.parent/'t1354-candidate116-va-final';I=O.parent/'t1357-sparse-incremental';W=Path('/home/icasula/e2-t1346-compose116');N='117-va-guard-ME1'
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


recipe=json.loads((P/'compose-recipe.json').read_text());inc=json.loads((I/'compose-recipe.json').read_text())
for stage in [P,I]:
 for n,v in json.loads((stage/'manifest.json').read_text()).items():assert sha(stage/n.replace(chr(92),'/'))==v['sha256'],n
assert sha(P/recipe['archive'])==recipe['archive_sha256']==inc['reference1354_sha256']
a=members(B/'candidate-inputs/libshadps4_videocore_sw2.a');b=members(P/recipe['archive'])
assert len(a)==len(b)==186
assert sorted(k for k in a if a[k]!=b[k])==sorted(recipe['changed'])
C=O/'candidate-inputs';shutil.copytree(P,C,dirs_exist_ok=True);shutil.copytree(I,C/'incremental',dirs_exist_ok=True)
lib=C/recipe['archive'];ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
for ob in inc['objects']:assert sha(I/ob['member'])==ob['sha256']
subprocess.run([ar,'rD',str(lib)]+[str(I/x['member']) for x in inc['objects']],check=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ranlib','-D',str(lib)],check=True)
c=members(lib);assert sorted(k for k in b if b[k]!=c[k])==sorted(inc['changed'])
for ob in inc['objects']:assert c[ob['member']]==ob['sha256']
assert sha(lib)==inc['standalone_archive_sha256']
for n in recipe['changed']:
 obj=I/n if n in inc['changed'] else P/n
 t=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h','-S',str(obj)],text=True);assert 'AArch64' in t and '.gnu.lto' not in t
identity=json.loads((B/'identity-effective.json').read_text());D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
for f in (W/'runtime/switch/build-116-command-blackbox-ME1').iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==identity['runtime']
for k in ['archives','corpus']:
 for path,h in identity[k].items():assert sha(path)==h,path
(R/'out').mkdir(exist_ok=True)
for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).symlink_to(W/'out'/n,target_is_directory=True)
for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:shutil.copy2(W/n,R/n)
prior=json.loads((B/'link-command.json').read_text());cmd=[s.replace('116-command-blackbox-ME1',N) for s in prior['command']];cmd=[('VIDEOCORE_LIB='+str(lib)) if s.startswith('VIDEOCORE_LIB=') else s for s in cmd]
write('archive-members.json',dict(base116=a,telemetry1354=b,candidate=c,changed=sorted(k for k in a if a[k]!=c[k]),unchanged=sum(a[k]==c[k] for k in a)))
identity.update(archive_sha256=sha(lib),recipe_sha256=sha(P/'compose-recipe.json'),manifest_sha256=sha(P/'manifest.json'),candidate_commit=inc['commit'],T1358='not available at link freeze; omitted',configs={})
for stage in [P,I]:
 for f in (stage/'configs/off').glob('*.cfg'):
  assert f.read_bytes()==b'0\n';identity['configs'][str(f)]=dict(bytes='300a',sha256=sha(f))
write('identity-prepared.json',identity);shutil.copy2(B/'reused-checks.json',O/'reused-checks.json');write('link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch')))
print('PASS: 13 changed from116; 3 incremental; original runtime/corpus/driver verified; T1358 omitted',flush=True)
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=R/'runtime/switch',env=os.environ|prior['env'],stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
