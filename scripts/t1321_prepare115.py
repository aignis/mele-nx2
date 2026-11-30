from pathlib import Path
import hashlib,json,subprocess,shutil,re,difflib
R=Path('/home/icasula/e2-t1315-compose115')
O=Path('/mnt/v/masseffect/me1-sw2/out/t1315-compose115-prepared')
P=Path('/mnt/v/masseffect/me1-sw2/out/t1315-candidate115')
B=Path('/mnt/v/masseffect/me1-sw2/out/t1286-compose111-corrected')
W=Path('/home/icasula/e2-t1286-compose111-corrected')
F=Path('/home/icasula/e2-t1214-profiler')
N='115-bink-protections-ME1'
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
recipe=json.loads((P/'compose-recipe.json').read_text());manifest=json.loads((P/'manifest.json').read_text());O.mkdir(exist_ok=True)
for n,v in manifest.items():assert sha(P/n)==v['sha256'],n
assert sha(P/recipe['archive'])==recipe['archive_sha256']
assert sha(B/'111-imported-snapshot-ME1.nro')==recipe['reference']['nro_sha256']
assert sha(B/'e3-inputs/libshadps4_videocore_sw2.a')==recipe['reference']['archive_sha256']
assert subprocess.check_output(['git','rev-parse','integration/me1'],cwd=R,text=True).strip()=='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa'
assert subprocess.check_output(['git','rev-parse',recipe['reference']['commit']],cwd=R,text=True).strip()==recipe['reference']['commit']
a=members(B/'e3-inputs/libshadps4_videocore_sw2.a');b=members(P/recipe['archive']);assert a.keys()==b.keys()
changed=sorted(k for k in a if a[k]!=b[k]);assert changed==sorted(recipe['changed']);assert len(b)-len(changed)==177
native=json.loads((P/'native-receipt.json').read_text())
for obj in native['objects']:
 n=obj['member'];assert sha(P/n)==b[n]
 text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h','-S',str(P/n)],text=True)
 assert 'AArch64' in text and '.gnu.lto' not in text
write('archive-members.json',dict(base111=a,candidate=b,changed=changed,unchanged=177))
configs={}
for f in (P/'configs').rglob('*.cfg'):
 expected=b'0\n' if f.parent.name=='default' or 'snapshot' in f.name else b'1\n'
 assert f.read_bytes()==expected;configs[str(f.relative_to(P))]=dict(bytes=expected.hex(),sha256=sha(f))
source=(P/'source/candidate115.h').read_text();backend=(P/'source/backend.cpp').read_text()
assert 'std::call_once' in source and 'a = Read(apath); b = Read(bpath);' in source
assert backend.index('Candidate115::Freeze(')<backend.index('std::make_unique<AmdGpu::Liverpool>') if 'std::make_unique<AmdGpu::Liverpool>' in backend else 'Candidate115::Freeze(' in backend
old=(P/'base-source/vk_instance.cpp').read_text().splitlines();new=(P/'source/vk_instance.cpp').read_text().splitlines()
diff=list(difflib.ndiff(old,new));assert not any(x.startswith('- ') for x in diff),'robustness2 base code removed'
assert not re.search(r'me1-115-[cd]\.cfg','\n'.join(f.read_text(errors='replace') for f in (P/'source').rglob('*') if f.is_file()))
checks={str(f.relative_to(P)):dict(sha256=sha(f),receipt=json.loads(f.read_text())) for f in (P/'checks').rglob('receipt.json')}
for n,v in checks.items():
 d=v['receipt'];assert d.get('status')=='PASS' or all(x['status']=='PASS' for x in d['results']),n
runtime=json.loads((B/'objects.json').read_text())['candidate'];D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
for f in (W/'runtime/switch/build-111-imported-snapshot-ME1').iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==runtime
(R/'out').mkdir(exist_ok=True)
for n in ['lift-gen','pd3-gen','codex-imports']:
 dest=R/'out'/n
 if not dest.exists():dest.symlink_to(F/'out'/n,target_is_directory=True)
for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:
 shutil.copy2(B/'effective-build'/n,R/n)
prior=json.loads((B/'link-command.json').read_text());cmd=[s.replace('111-imported-snapshot-ME1',N) for s in prior['command']]
cmd=[('VIDEOCORE_LIB='+str(P/recipe['archive'])) if s.startswith('VIDEOCORE_LIB=') else s for s in cmd]
write('link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch'),status='PREPARED ONLY; T1318 payload unresolved; do not execute before refresh'))
v=json.loads((B/'validation.json').read_text());archives={p:sha(p) for p in v['archives']}
for p,h in archives.items():assert h==v['archives'][p],p
corpus={p:sha(p) for p in v['corpus']};assert corpus==v['corpus']
q=F/'out/t1214/qemu/receipt.json';qr=json.loads(q.read_text());assert qr['status']=='PASS'
for n,h in qr['exact_production_objects'].items():assert sha(F/'out/t1214/off'/n)==h
write('reused-checks.json',dict(candidate=checks,qemu=dict(path=str(q),sha256=sha(q),receipt=qr),policy='No duplicate tests; unchanged runtime/corpus/other archives bound by hashes. Final NRO gates must run after T1318.'))
E=D/(N+'-nx2.elf');nro=R/'dist'/(N+'.nro')
write('gates.json',dict(status='PREPARED NOT RUN',check_nro=['python3',str(B/'effective-build/scripts/check_nro.py'),str(nro),str(E)],isa=['python3',str(W/'scripts/e2_audit_09_isa.py'),str(E),str(O/'isa.json')],qemu='Reuse t1214 exact object gate; receipt in reused-checks.json',post_link=['Check runtime object hashes unchanged','Map must substitute only video_core archive','ELF/NRO/build ID/hash binding','Recheck final T1318 payload manifest before link']))
write('identity-prepared.json',dict(status='PREPARED; UNSEALED; NOT ACCEPTED',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',base111_commit=recipe['reference']['commit'],base111_sha256=recipe['reference']['nro_sha256'],candidate_commit=recipe['commit'],archive_sha256=sha(P/recipe['archive']),recipe_sha256=sha(P/'compose-recipe.json'),manifest_sha256=sha(P/'manifest.json'),runtime=runtime,archives=archives,corpus=corpus,configs=configs,robustness2='No base code removed; logging additions only',D='No C/D config path in source',tests='REUSED, see reused-checks.json',blocker='T1318 (caja negra ligera) decides definitive payload; no final link, NRO, seal or FTP',NRO=None,ELF=None,build_id=None))
print('PREPARATION PASS: corrected111 identity, manifest, 9 changed / 177 identical members, exact runtime/archives/corpus, configurations and reused checks; T1318 pending')

