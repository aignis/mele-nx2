from pathlib import Path
import subprocess,json,hashlib,shutil,os,shlex,tempfile
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1129-devicelost');S=Path('/home/icasula/e3-t1132/out/final');O=R/'out/t1135';O.mkdir(parents=True,exist_ok=True)
N='94-dispatch-isolate-ME1';OLD='93-dispatch-isolate-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
receipt=json.loads((S/'receipt.json').read_text());lib=S/'libshadps4_videocore_sw2.a'
assert receipt['source_commit']=='5540155ba29fb16d77c97650b24aa497b0a8131b' and sha(lib)==receipt['library_sha256']
base=json.loads((B/'out/t1129/input-receipt.json').read_text())
assert base['library_sha256']==receipt['base_library_sha256']
with tempfile.TemporaryDirectory(dir=O) as tmp:
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',str(lib)],'archive.log',Path(tmp))
 members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert len(members)==186 and members==receipt['members'] and members.keys()==base['members'].keys()
changed=[n for n in members if members[n]!=base['members'][n]];assert set(changed)==set(receipt['rebuilt']) and len(changed)==2
from t1076_overlay import generate
sealed=Path('/home/icasula/e2-t1062-nro89/out/t1059/tree')
with tempfile.TemporaryDirectory(dir=O) as tmp:
 tree=Path(tmp)/'tree';shutil.copytree(sealed,tree,symlinks=True);generate(tree,R)
 oldtree=Path('/home/icasula/e3-t1125/out/candidate/tree')
 delta={str(f.relative_to(tree)):sha(f) for f in tree.rglob('*') if f.is_file() and (not (oldtree/f.relative_to(tree)).exists() or sha(f)!=sha(oldtree/f.relative_to(tree)))}
 assert delta==receipt['new_files']
assert not subprocess.check_output(['git','diff','c0839d99','HEAD','--','runtime'],cwd=R,text=True)
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1129/objects.json').read_text())['candidate']
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
shutil.copyfile(lib,O/lib.name);shutil.copyfile(S/'receipt.json',O/'input-receipt.json')
prior=json.loads((B/'out/t1129/link-command.json').read_text());env=os.environ|prior['env'];cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(O/lib.name)) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
assert not any('T1122' in x for x in cmd)
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env']),indent=2))
assert not list(D.glob('*.elf')) and not list(D.glob('*.map'))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert before==after
(O/'objects.json').write_text(json.dumps(dict(base93=before,candidate=after),indent=2))
# Corpus response must be exactly the original93 response, with no C++ replacement.
original=Path(next(x.split('=',1)[1] for x in cmd if x.startswith('SWITCH_CORPUS_RSP=')))
generated=next((R/'out').glob(N+'-objects-*.rsp'));assert generated.read_bytes()==original.read_bytes()
(O/'verification.json').write_text(json.dumps(dict(task='T1129 (localizacion DeviceLost)',source=receipt['source_commit'],base93='c0839d99',members=members,changed_members=changed,unchanged_members=184,runtime_objects_unchanged=len(before),runtime_source_exact93=True,cpp=False,overlay91=False,corpus_sha256=sha(original),library_sha256=sha(lib),effective_overlay=delta,reused_tests='E3 tests/t1132/test.py in mandatory library build; real writer, primary/fallback, partial/fsync, interrupted waits; inherited90 CPU/HLE mock control',free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30),indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
print('LINK CHECK ISA PASS',flush=True)
