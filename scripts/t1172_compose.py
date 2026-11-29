from pathlib import Path
import subprocess,json,hashlib,shutil,os,tempfile
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1144-dispatch-journal');S=Path('/mnt/v/masseffect/me1-sw2/out/t1172-capture');O=R/'out/t1172-compose';O.mkdir(parents=True,exist_ok=True)
N='101-dispatch-capture-ME1';OLD='96-dispatch-journal-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
receipt=json.loads((S/'receipt.json').read_text());lib=S/'libshadps4_videocore_sw2.a'
assert receipt['source_commit'].startswith('1c6d0e01') and sha(lib)==receipt['library_sha256']=='09e7d778cf82cf3fe82f3cffd2275b90ffa051b5bb15aab967c2d20809638b20'
base=json.loads((B/'out/t1144/input-receipt.json').read_text());assert base['library_sha256']==receipt['base_library_sha256']
with tempfile.TemporaryDirectory(dir=O) as tmp:
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',str(lib)],'archive.log',Path(tmp));members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert len(members)==186 and members==receipt['members'] and members.keys()==base['members'].keys()
changed=[n for n in members if members[n]!=base['members'][n]];assert set(changed)==set(receipt['rebuilt']) and len(changed)==7
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1144/objects.json').read_text())['candidate']
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
shutil.copyfile(lib,O/lib.name);shutil.copyfile(S/'receipt.json',O/'input-receipt.json')
prior=json.loads((B/'out/t1144/link-command.json').read_text());env=os.environ|prior['env'];cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(O/lib.name)) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
assert not any('T1122' in x or '--wrap' in x for x in cmd)
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env']),indent=2))
assert not list(D.glob('*.elf')) and not list(D.glob('*.map'))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert before==after
(O/'objects.json').write_text(json.dumps(dict(base96=before,candidate=after),indent=2))
original=Path(next(x.split('=',1)[1] for x in cmd if x.startswith('SWITCH_CORPUS_RSP=')));generated=next((R/'out').glob(N+'-objects-*.rsp'));assert generated.read_bytes()==original.read_bytes()
base_manifest=json.loads((Path('/mnt/v/masseffect/me1-sw2/out/t1144')/'manifest.json').read_text())
reference=dict(producer='/home/icasula/e1-spin-fastpath/src',integration_base=subprocess.check_output(['git','rev-parse','integration/me1'],cwd=R,text=True).strip(),base96_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=B,text=True).strip(),base96_manifest=base_manifest,link_input_files={x:sha(x) for x in cmd if len(x)<240 and Path(x).is_file()},base_link_command=prior)
(O/'reference-receipt.json').write_text(json.dumps(reference,indent=2))
(O/'verification.json').write_text(json.dumps(dict(task='T1172 (captura acotada del dispatch)',source=receipt['source_commit'],base96=reference['base96_commit'],members=members,changed_members=changed,unchanged_members=179,runtime_objects_unchanged=len(before),cpp=False,hle100=False,slm_added=False,corpus_sha256=sha(original),library_sha256=sha(lib),reused_qemu=receipt['host_test'],Horizon='PENDING',CPU_concurrency='guest writers and priority callbacks not frozen; no multiresource transaction',cause_demonstrated=False,FTP=False),indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
print('LINK CHECK ISA PASS',flush=True)
