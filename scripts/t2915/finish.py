from pathlib import Path
import json,hashlib,subprocess,datetime,shutil
repo=Path(__file__).resolve().parents[2]
root=Path('V:/masseffect/me1-sw2/out/t2915')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
native=json.loads((root/'native/receipt.json').read_text())
arm=json.loads((root/'arm64/receipt.json').read_text())
assert native['returncode']==arm['returncode']==0 and native['result']==arm['result']
assert 'candidate_dispatches=47936 ' in native['result']
assert native['reference_object_sha256']=='89c68935a31846df73265aae69a28803dd19baa7462d5cab304f7dd141e58470'
original=repo/'metadata/tasks/T2903/receipt.json'
old=json.loads(original.read_text())
prior=Path('V:/masseffect/me1-sw2/out/t2903/final')
for n,h in old['source_manifest'].items():assert sha(prior/'sources'/n)==h,n
preserved={str(prior/'sources'/n):h for n,h in old['source_manifest'].items()}
snapshot=json.loads(subprocess.check_output(['git','-C',str(repo),'show','501ada9c:metadata/tasks/T2910/receipt.json']))
for n,h in snapshot['t2903_artifacts_preserved'].items():
 path=prior/n
 assert sha(path)==h,n
 preserved[str(path)]=h
sources=root/'sources';sources.mkdir(exist_ok=True)
for n,h in native['compiled_inputs'].items():
 # Access WSL sources only through wsl, never through a network path.
 raw=subprocess.check_output(['wsl','-d','Ubuntu','--','cat',n])
 assert hashlib.sha256(raw).hexdigest()==h,n
 (sources/Path(n).name).write_bytes(raw)
raw=subprocess.check_output(['git','-C',str(repo),'show',native['commit']+':scripts/t2915/emit.py'])
(sources/'emit.py').write_bytes(raw)
manifest={p.name:sha(p) for p in sources.iterdir() if p.is_file()}
(root/'sources-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
recipe=dict(task='T2915',code_commit=native['commit'],base='ea4521b6c009aa77974f900ed1e4bc7e48d8ac6d',
 reference_commit='3febcd8c6f94d0591b50424f4ca2b27e5de3316a',sources='out/t2915/sources',
 native_recipe='python3 scripts/t2915/run.py --repo . --inputs /mnt/v/masseffect/me1-sw2/out/t2885/inputs --out /mnt/v/masseffect/me1-sw2/out/t2915/repeat/native --build /home/icasula/me1-build/t2915-repeat --resume-flags --helpers-commit 3b5ac1ae',
 qemu_recipe='python3 scripts/t2915/qemu.py /mnt/v/masseffect/me1-sw2/out/t2915/repeat',
 counts=dict(reference=120128,t2903=75520,candidate=47936,predicted=47936,prediction_delta=0,avoided_reference=72192,avoided_t2903=27584),
 limits=['Same 1152 tree traversals and mixed quotas 1/2/3/7/31 as T2903; no wall-time performance claim.',
 'Quota includes terminal instruction; CALL/RET/branch set exact RIP and return before executing target.',
 'Insufficient quota executes only entry instruction; interior entries and quota zero preserved.',
 'Inherited semantic helpers from T2894; no T2910 port and no corpus/NRO/scheduler acceptance.',
 'Original inputs inherited via T2885 execution hashes; partial source provenance. No additional upstream imports.'])
(root/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
receipt=dict(task='T2915',result='PASS_NATIVE_AND_QEMU',code_commit=native['commit'],base=recipe['base'],packet='out/t2915',
 preservation_snapshot='501ada9c:metadata/tasks/T2910/receipt.json',sources=manifest,native=native,arm64=arm,counts=recipe['counts'],preserved_t2903=preserved,
 free_bytes={drive:shutil.disk_usage(drive+':/').free for drive in ['C','V']},
 wsl_vhdx_bytes=Path('C:/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx').stat().st_size,
 time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
meta=repo/'metadata/tasks/T2915';meta.mkdir(parents=True,exist_ok=True)
(meta/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS packet',len(manifest),'sources; preserved T2903',len(preserved),'files; dispatch delta=0')
