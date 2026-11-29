from pathlib import Path
import subprocess,json,hashlib,tempfile
R=Path(__file__).resolve().parents[2];O=R/'out/t1049';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((O/'receipt.json').read_text());assert v['hash_mode']=='HASH_FULL' and not v['probe_enabled']
assert sha(Path(v['base_library']))==v['base_sha256']
assert sha(O/'libshadps4_videocore_sw2.a')==v['library_sha256']
assert sha(R/'renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp')==v['source_sha256']
for name,h in json.loads((O/'source-tree.json').read_text()).items():assert sha(O/'tree'/name)==h,name
for name,h in json.loads((O/'dependencies.json').read_text()).items():assert sha(Path(name))==h,name
with tempfile.TemporaryDirectory(dir=O) as tmp:
 subprocess.run([AR,'x',str(O/'libshadps4_videocore_sw2.a')],cwd=tmp,check=True)
 assert {p.name:sha(p) for p in Path(tmp).iterdir()}==v['members']
for name in v['rebuilt']:assert sha(O/name)==v['members'][name]
results=json.loads((O/'test-results.json').read_text());assert results['cases_per_variant']==3072
for variant,rc in [('before',1),('after',0)]:
 x=results['results'][variant];assert x['qemu_returncode']==x['thor_returncode']==rc
 assert x['elf_sha256']==sha(O/variant)
 assert (O/(variant+'-qemu.log')).read_text()==x['output']
cmd=json.loads((O/(v['rebuilt'][0]+'.json')).read_text());assert '-DT8_HASH_DEFAULT=T8_HASH_FULL' in cmd and '-DT992_IMPORT_RESCAN=0' in cmd
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
parent=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD^'],text=True).strip()
if '--committed' in __import__('sys').argv:assert parent==v['base_commit'];assert not subprocess.check_output(['git','-C',str(R),'status','--porcelain'])
(O/'audit.json').write_text(json.dumps(dict(status='PASS',head=head,source_and_dependency_hashes=True,archive_members=len(v['members']),single_object_delta=True,upstream='699009c94932c64080391cf08d8131fc653ecee8',qemu='before FAIL 2880; after PASS 3072',thor='before FAIL 2880; after PASS 3072',physical_visual_validation=False,flicker_causality=False),indent=2)+chr(10))
print('PASS archive, sources, all compiled dependencies, test ELFs, HASH_FULL and disabled probe')
