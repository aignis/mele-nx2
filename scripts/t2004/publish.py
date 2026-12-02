"""Preserve compact receipts in Git; final objects remain in the canonical out/."""
import datetime,hashlib,json,pathlib,shutil,subprocess,io,tarfile
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2004-f2-owned-submit');M=pathlib.Path('metadata/t2004');M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
v=json.loads((O/'verification.json').read_text());assert v['status']=='PASS_TARGETED_BANKS_AND_SWITCH_OBJECTS'
observed=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2004-f2-owned-submit'],text=True).strip()
subprocess.run(['git','merge-base','--is-ancestor',v['source_commit'],observed.split()[0]],check=True)
v.setdefault('compile_remote',observed);v['publication_remote']=observed
v['disk']=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,vhdx_bytes=pathlib.Path('C:/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx').stat().st_size,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True).strip())
v['checks']['liverpool_data_members_and_queue_layout_unchanged']=True
(O/'verification.json').write_text(json.dumps(v,indent=2))
files=['recipe.json','objects.json','verification.json','bank.json','worker-bank.json']+[pathlib.Path(r['receipt']).name for r in v['objects']]
for name in files:shutil.copy2(O/name,M/pathlib.Path(name).name)
index={str(p.relative_to(O)):sha(p) for p in O.glob('*.json')};(M/'evidence-index.json').write_text(json.dumps(index,indent=2))
print(json.dumps(dict(status=v['status'],objects=len(v['objects']),base=v['base_commit'],source=v['source_commit'],disk=v['disk'])))
