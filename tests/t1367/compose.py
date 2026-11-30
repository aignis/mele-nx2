from pathlib import Path
import json,hashlib,subprocess,shutil,os
R=Path('/home/icasula/e2-t1367-compose118');O=Path('/mnt/v/masseffect/me1-sw2/out/t1367-compose118');B=O.parent/'t1361-compose117';P=O/'candidate-inputs';I=B/'candidate-inputs/incremental';W=Path('/home/icasula/e2-t1361-compose117');N='118-va-guard-fixed-ME1'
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



C=P;lib=C/'libshadps4_videocore_sw2.a';recipe=json.loads((C/'compose-recipe.json').read_text());a=members(B/'candidate-inputs/libshadps4_videocore_sw2.a');c=members(lib)
assert len(a)==len(c)==186
assert a['src__video_core__renderer_vulkan__vk_instance.cpp.o']=='3327181299538b608b0b094edc7204eca466bad3cdab638340d50895bd232ede'
identity=json.loads((B/'identity-effective.json').read_text());D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
for f in (W/'runtime/switch/build-117-va-guard-ME1').iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==identity['runtime']
for k in ['archives','corpus']:
 for path,h in identity[k].items():assert sha(path)==h,path
(R/'out').mkdir(exist_ok=True)
for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).is_symlink() or (R/'out'/n).symlink_to(W/'out'/n,target_is_directory=True)
for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:shutil.copy2(W/n,R/n)
prior=json.loads((B/'link-command.json').read_text());cmd=[s.replace('117-va-guard-ME1',N) for s in prior['command']];cmd=[('VIDEOCORE_LIB='+str(lib)) if s.startswith('VIDEOCORE_LIB=') else s for s in cmd]
write('archive-members.json',dict(base117=a,candidate=c,changed=sorted(k for k in a if a[k]!=c[k]),unchanged=sum(a[k]==c[k] for k in a)))
identity.update(archive_sha256=sha(lib),recipe_sha256=sha(P/'compose-recipe.json'),manifest_sha256=sha(P/'manifest.json'),candidate_commit='22f4e53 + f9f5d691',T1358='f9f5d691 merged and all14 rebuilt',configs={})
for stage in [P,I]:
 for f in (stage/'configs/off').glob('*.cfg'):
  assert f.read_bytes()==b'0\n';identity['configs'][str(f)]=dict(bytes='300a',sha256=sha(f))
write('identity-prepared.json',identity);shutil.copy2(B/'reused-checks.json',O/'reused-checks.json');write('link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch')))
print('PASS: merged118, original117 runtime/corpus/driver verified',flush=True)
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=R/'runtime/switch',env=os.environ|prior['env'],stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
