from pathlib import Path
import json,hashlib,subprocess,shutil,os
R=Path('/home/icasula/e2-t1346-compose116');O=Path('/mnt/v/masseffect/me1-sw2/out/t1346-compose116');P=O.parent/'t1334-candidate116';B=O.parent/'t1321-compose115';W=Path('/home/icasula/e2-t1315-compose115');N='116-command-blackbox-ME1'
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

recipe=json.loads((P/'compose-recipe.json').read_text())
for n,v in json.loads((P/'manifest.json').read_text()).items():assert sha(P/n)==v['sha256'],n
assert sha(P/recipe['archive'])==recipe['archive_sha256']
a=members(B/'candidate-inputs/libshadps4_videocore_sw2.a');b=members(P/recipe['archive'])
assert sha(B/'candidate-inputs/libshadps4_videocore_sw2.a')==recipe['base115_archive_sha256']
changed=sorted(k for k in a if a[k]!=b[k]);assert changed==sorted(recipe['changed']) and len(changed)==12 and len(b)-len(changed)==174
assert sorted(k for k in a if a[k]==b[k])==sorted(recipe['unchanged'])
for n in changed:
 assert sha(P/n)==b[n]
 t=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h','-S',str(P/n)],text=True);assert 'AArch64' in t and '.gnu.lto' not in t
assert a['src__video_core__renderer_vulkan__vk_instance.cpp.o']==b['src__video_core__renderer_vulkan__vk_instance.cpp.o']
configs=list((P/'configs/off').glob('*.cfg'));assert len(configs)==3
for f in configs:assert f.read_bytes()==b'0\n'
assert json.loads((P/'checks-receipt.json').read_text())['status']=='PASS'
identity=json.loads((B/'identity-effective.json').read_text());runtime=identity['runtime'];D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
for f in (W/'runtime/switch/build-115-bink-protections-ME1').iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==runtime
for k in ['archives','corpus']:
 for p,h in identity[k].items():assert sha(p)==h
(R/'out').mkdir(exist_ok=True)
for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).symlink_to(W/'out'/n,target_is_directory=True)
for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:shutil.copy2(W/n,R/n)
prior=json.loads((B/'link-command.json').read_text());cmd=[s.replace('115-bink-protections-ME1',N) for s in prior['command']];cmd=[('VIDEOCORE_LIB='+str(P/recipe['archive'])) if s.startswith('VIDEOCORE_LIB=') else s for s in cmd]
write('archive-members.json',dict(base115=a,candidate=b,changed=changed,unchanged=174))
identity.update(archive_sha256=sha(P/recipe['archive']),recipe_sha256=sha(P/'compose-recipe.json'),manifest_sha256=sha(P/'manifest.json'),configs={str(f.relative_to(P)):dict(bytes=f.read_bytes().hex(),sha256=sha(f)) for f in configs},candidate_commit=recipe['commit'],integration_base=subprocess.check_output(['git','rev-parse','integration/me1'],cwd=R,text=True).strip())
identity['known_limits']={k:recipe[k] for k in ['coverage','capture','commands','decoder_hook','pending']};write('identity-prepared.json',identity);shutil.copy2(B/'reused-checks.json',O/'reused-checks.json');write('link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch')))
print('PASS payload, 12 changed / 174 intact, A/B/copy OFF, robustness2 intact, exact115 runtime/corpus/archives',flush=True)
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=R/'runtime/switch',env=os.environ|prior['env'],stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
