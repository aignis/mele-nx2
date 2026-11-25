from pathlib import Path
import shutil,json,subprocess,sys,hashlib
repo=Path(__file__).resolve().parents[2];bank=Path(sys.argv[1]);assert bank.is_absolute() and not bank.exists();bank.mkdir()
source=Path('/home/icasula/e1-t100-host-build');shutil.copytree(source/'project',bank/'project',symlinks=True);shutil.copytree(source/'build',bank/'build',symlinks=True)
subprocess.run(['patch','-p1','-i',str(Path(__file__).with_name('capture-hooks.patch'))],cwd=bank/'project',check=True)
c=json.loads((source/'commands.json').read_text())[0]['command'];c=['BUILD='+str(bank/'build') if x.startswith('BUILD=') else x for x in c]+['JOBDUMP=1','-B'];(bank/'build-command.json').write_text(json.dumps(c,indent=2))
with (bank/'build.log').open('w') as f:subprocess.run(c,cwd=bank/'project/runtime/host',stdout=f,stderr=f,check=True)
print(bank/'build/lift-host');print(hashlib.file_digest((bank/'build/lift-host').open('rb'),'sha256').hexdigest())

identity=json.loads((Path(__file__).parent/"results/preparation.json").read_text());identity.update(binary=str(bank/"build/lift-host"),binary_sha256=hashlib.file_digest((bank/"build/lift-host").open("rb"),"sha256").hexdigest());(bank/"identity.json").write_text(json.dumps(identity,indent=2))
