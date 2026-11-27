"""Export identified importer and sealed engine sources, without game or toolchains."""
import hashlib,json,subprocess,sys
from pathlib import Path
repo=Path(sys.argv[1]);out=Path(sys.argv[2]);assert not out.exists()
def git(*args):return subprocess.check_output(['git','-C',str(repo),*args])
assert not git('status','--porcelain'),'Dirty repository'
commit=git('rev-parse','HEAD').decode().strip();engine='46d1fcaa1bde5d9cdfa7d3a20b67b9793fe6a6d5';records={}
assert git('ls-remote','origin','refs/heads/e2/t583-prepare-gui').decode().split()[0]==engine,'Sealed engine remote mismatch'
def export(rev,name,target):
 data=git('show',rev+':'+name);p=out/target;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 records[target]={'commit':rev,'git_path':name,'git_blob':git('rev-parse',rev+':'+name).decode().strip(),'git_blob_sha256':hashlib.sha256(data).hexdigest(),'export_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':len(data),'lf':data.count(b'\n'),'crlf':data.count(b'\r\n'),'line_ending_conversion':False}
for name in ['tools/prepare_importer.py','tools/prepare_engine_host.py','scripts/build-importer.ps1','scripts/export_importer.py','scripts/test_importer.py','scripts/prepare-exe-requirements.txt','docs/importer.txt']:
 export(commit,name,name)
export(commit,'tools/prepare_backend.json','resources/backend.json')
files=['tools/prepare_sd.py','tools/prepare_sd_native.py','tools/extract_self.py','tools/verify_guest_package.py','tools/gen_filelist.py','tools/ps4elf.py','scripts/prepare-sd.cmd']
files+=git('ls-tree','-r','--name-only',engine,'loader').decode().splitlines()
for name in files:export(engine,name,'resources/engine/'+name)
source={'revision':engine,'clean':True,'remote_verified':True,'files':{name:records['resources/engine/'+name]['export_sha256'] for name in files},'export_scope':'Required sealed engine sources only; no game, corpus, SDK or shaders'}
(out/'resources/engine/source.json').write_text(json.dumps(source,indent=2),encoding='utf-8')
info={'commit':commit,'engine_commit':engine,'entry':'tools/prepare_importer.py','source_sha256':records['tools/prepare_importer.py']['export_sha256'],'files':records,'clean':True}
(out/'export.json').write_text(json.dumps(info,indent=2),encoding='utf-8');print(commit)
