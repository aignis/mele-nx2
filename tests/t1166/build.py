"""Compile observer objects over exact98; never compose an NRO or edit the driver."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];T=R/'tests/t1166';O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>20*1024**3
D=Path('/opt/devkitpro/devkitA64/bin');AR=D/'aarch64-none-elf-ar';DR=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a');L='libshadps4_videocore_sw2.a'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(DR)=='7e2643ffa1db263cae45ae3d3568fbab40e6ecd25838351035a622f1b583d15e'
base=Path('/mnt/v/masseffect/me1-sw2/out/t1159-diagnosis');receipt=json.loads((base/'receipt.json').read_text());assert receipt==json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1161/input-receipt.json').read_text());assert sha(base/L)==receipt['library_sha256']
with tempfile.TemporaryDirectory() as tmp:
 subprocess.run([AR,'x',DR,'vulkan.o'],cwd=tmp,check=True)
 subprocess.run(['python3',T/'coverage.py',Path(tmp)/'vulkan.o',O/'coverage.json'],check=True)
 for contract in [R/'tests/t1149/abi-sections.json',T/'abi-sections.json']:
  for name,row in json.loads(contract.read_text()).items():
   p=Path(tmp)/'section';subprocess.run([D/'aarch64-none-elf-objcopy','--dump-section','.text.'+name+'='+str(p),Path(tmp)/'vulkan.o'],check=True);assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes']
old=Path('/home/icasula/e3-t1141/out/candidate/tree');tree=O/'tree';shutil.copytree(old,tree,symlinks=True);shutil.copytree(R/'renderer/switch_videocore/slm',tree/'t1149')
recipes=Path('/home/icasula/e1-t1024-instrumentation/out/t1024');recipe=json.loads((recipes/'src__video_core__renderer_vulkan__vk_instance.cpp.o.json').read_text());objects=[]
for unit in ['hooks','wrappers','native','arena']:
 name='t1149_'+unit+'.o';cmd=[w.replace(str(recipes/'tree'),str(tree)) for w in recipe];cmd[cmd.index('-c')+1]=str(tree/'t1149'/(unit+'.cpp'));cmd[cmd.index('-o')+1]=str(O/name);cmd[cmd.index('-MF')+1]=str(O/(name+'.d'))
 (O/(name+'.json')).write_text(json.dumps(cmd));
 with (O/(name+'.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
 objects.append(name)
size_text=subprocess.check_output([D/'aarch64-none-elf-size',*[O/n for n in objects]],text=True)
observer_bound=sum(sum(map(int,line.split()[:3])) for line in size_text.splitlines()[1:]);assert observer_bound<4*1024*1024
(O/'observer-size.txt').write_text(size_text)
shutil.copyfile(base/L,O/L);subprocess.run([AR,'rs',O/L,*[O/n for n in objects]],check=True)
shutil.copyfile(base/'ouncevk_channel_tap.o',O/'ouncevk_channel_tap.o');assert sha(O/'ouncevk_channel_tap.o')==receipt['tap_object_sha256']
with tempfile.TemporaryDirectory() as tmp:
 subprocess.run([AR,'x',O/L],cwd=tmp,check=True);members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert set(members)-set(receipt['members'])=={'t1149_arena.o'}
assert {n for n in receipt['members'] if members[n]!=receipt['members'][n]}=={'t1149_hooks.o','t1149_wrappers.o','t1149_native.o'}
subprocess.run([D/'aarch64-none-elf-ld','-r',*[O/n for n in objects],O/'ouncevk_channel_tap.o','-o',O/'probe-linkcheck.o'],check=True)
assert sha(DR)==receipt['driver_sha256']
result=dict(task='T1166 (reservas directas de arena)',source_commit=subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip(),base98_library_sha256=receipt['library_sha256'],driver_sha256=sha(DR),library_sha256=sha(O/L),members=members,rebuilt=objects,tap_object_sha256=sha(O/'ouncevk_channel_tap.o'),link_wrap=receipt['link_wrap'],arm_B_disabled=True,guest_always_disabled=True,probe_only=True,files={p.name:sha(p) for p in (tree/'t1149').iterdir() if p.is_file()},abi_sections=10,observer_image_bound_bytes=observer_bound,observer_fixed_budget_bytes=4*1024*1024)
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS library',result['library_sha256'],'members',len(members),'only 3 changed + arena added; driver intact')
