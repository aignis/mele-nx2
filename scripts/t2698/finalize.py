"""WSL: preserve accepted archive members and replace only coherent T2698 objects."""
from pathlib import Path
import hashlib,json,subprocess,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2698');base=O.parent/'t2181-f2/libvideocore-f2.a';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
identity=json.loads((O.parent/'t2610-v1/identity.json').read_text());assert sha(base)==identity['selected']['switch'][str(base)]
build=json.loads((O/'build.json').read_text());delta=O/'libvideocore-t2698.a';assert sha(delta)==build['archive_sha256']
archive=O/'libvideocore-full-t2698.a';shutil.copy2(base,archive)
subprocess.run([AR,'r',str(archive)]+[str(O/x['unit']) for x in build['objects']],check=True)
names=subprocess.check_output([AR,'t',str(base)],text=True).splitlines();after=subprocess.check_output([AR,'t',str(archive)],text=True).splitlines();assert names==after and len(set(names))==len(names)
replacements={x['unit']:x['sha256'] for x in build['objects']};members=[]
for name in names:
 before=hashlib.sha256(subprocess.check_output([AR,'p',str(base),name])).hexdigest();actual=hashlib.sha256(subprocess.check_output([AR,'p',str(archive),name])).hexdigest()
 assert actual==replacements.get(name,before)
 members.append(dict(name=name,before=before,after=actual,recompiled=name in replacements))
result=dict(task='T2698',source_commit=build['commit'],accepted_base='1322890a6d28708e1c55879b2825b3227c39711c',archive=str(archive),sha256=sha(archive),base_archive=str(base),base_sha256=sha(base),members=members,tests='Actual baseline/new BindBuffers bodies with ASan/UBSan:512 cases; outer texture-first BindResources unchanged except plan lookup. GPU and callers modeled, not physically executed.',provenance='New objects have compile receipts; inherited members preserved by hash, no global source-object PASS',no_nro=True)
(O/'archive.json').write_text(json.dumps(result,indent=2));print('FULL ARCHIVE PASS',len(members),'members',len(replacements),'recompiled')
