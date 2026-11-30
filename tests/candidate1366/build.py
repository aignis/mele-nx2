import ast,json,shutil,subprocess,sys,hashlib,difflib,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'candidate1357'))
from platform_patch import insert_guard,switch_span
PREFIX='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,default=Path('/home/icasula/e3-116/t1357-sparse'));ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();base=args.base;out=args.out;out.mkdir(exist_ok=False);shutil.copytree(base/'source',out/'source')
 tree=ast.parse((Path(__file__).resolve().parents[1]/'candidate1357/build.py').read_text());bodies=[n.value.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='create' for t in n.targets)];assert len(bodies)==1;body=bodies[0]
 p=out/'source/vk_instance.cpp';old=p.read_text();assert old.count('\n'+body)==1
 updated=insert_guard(old.replace('\n'+body,'',1),body);p.write_text(updated)
 # Explicitly reject duplicate/wrong/absent platform anchors.
 checks=[]
 for name,bad in [('missing_platform',old.replace('#ifdef __SWITCH__','#ifdef WRONG_PLATFORM')),('duplicate_init',old.replace('    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);','    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);\n    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);')),('absent_init',old.replace('    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);',''))]:
  try:insert_guard(bad.replace('\n'+body,'',1),body)
  except AssertionError:checks.append(name)
  else:raise AssertionError('accepted invalid '+name)
 r=json.loads((base/'native-receipt.json').read_text());row=next(x for x in r['objects'] if x['member'].endswith('vk_instance.cpp.o'));c=row['command'].copy();c.insert(1,'-I'+str(out/'source'));c[c.index('-c')+1]=str(p);c[c.index('-o')+1]=str(out/row['member']);c[c.index('-MF')+1]=str(out/row['member'])+'.d'
 with (out/'build.log').open('w') as f:subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True)
 obj=out/row['member'];assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(obj)],text=True)
 (out/'disassembly.txt').write_text(subprocess.check_output([PREFIX+'objdump','-drC',str(obj)],text=True))
 (out/'create-device.asm').write_text(subprocess.check_output([PREFIX+'objdump','-drC','-j','.text._ZN6Vulkan8Instance12CreateDeviceEv',str(obj)],text=True))
 (out/'delta.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),updated.splitlines(True),fromfile='a/vk_instance.cpp',tofile='b/vk_instance.cpp')))
 row.update(command=c,source_sha256=sha(p),object_sha256=sha(obj));receipt=dict(task='T1366 (correccion de guardia Switch)',reference_object_sha256=sha(base/row['member']),object=row,negative_transform_checks=checks,protected_sources={n:sha(out/'source'/n) for n in ['blackbox116.h','vk_scheduler.cpp','vk_master_semaphore.cpp','backend.cpp','va1354.h','sparse1357.h']})
 assert all(sha(base/'source'/n)==v for n,v in receipt['protected_sources'].items())
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS',row['object_sha256'],checks)
if __name__=='__main__':main()
