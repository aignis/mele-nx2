from pathlib import Path
import subprocess,json,hashlib,os,shutil
root=Path(__file__).resolve().parents[2];out=root/'out/t118';out.mkdir(parents=True,exist_ok=True);overlay=out/'overlay';overlay.mkdir(exist_ok=True)
env={**os.environ,'T8_OVERLAY_ROOT':str(overlay),'T8_DRAIN_OVERLAY_INPUT':str(root/'scripts/t8_drain_overlay.py'),'T8_DRAIN_LIBRARY':'/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate09-library-closure/libshadps4_videocore_sw2.a','DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64'}
commands=[]
def run(cmd,name):
 print(name,flush=True)
 with (out/(name+'.log')).open('w') as f:p=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
 commands.append(dict(command=list(map(str,cmd)),name=name,rc=p.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));assert p.returncode==0,name
run(['python3','-B',str(root/'scripts/t8_prepare_overlay.py')],'overlay')
base=Path('/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate09-library-closure/libshadps4_videocore_sw2.a');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
cmds=json.loads(Path('/home/icasula/e1-b5-finalclose-build-20261124/commands.json').read_text());old=next(x['command'] for x in cmds if '-c' in x['command']);flags=old[1:old.index('-c')];flags=[x.replace('/home/icasula/e1-b5-finalclose-build-20261124/include',str(overlay/'include')).replace('/home/icasula/e1-console-crash',str(root)) for x in flags]
rels=['video_core/renderer_vulkan/vk_rasterizer.cpp','video_core/renderer_vulkan/vk_pipeline_cache.cpp','shader_recompiler/backend/spirv/emit_spirv_integer.cpp','shader_recompiler/ir/passes/shared_memory_barrier_pass.cpp'];objects=[]
for rel in rels:
 name='src__'+rel.replace('/','__')+'.o';obj=out/name
 run([old[0],*flags,'-MMD','-MF',str(obj)+'.d','-c',str(overlay/'src'/rel),'-o',str(obj)],Path(rel).stem);objects.append(obj)
lib=out/base.name;shutil.copyfile(base,lib);run([sdk+'ar','r',str(lib),*map(str,objects)],'archive');run([sdk+'ranlib','-D',str(lib)],'index')
names=subprocess.check_output([sdk+'ar','t',str(lib)],text=True).splitlines();assert len(names)==185 and len(set(names))==185
changed=[]
for name in names:
 before=subprocess.check_output([sdk+'ar','p',str(base),name]);after=subprocess.check_output([sdk+'ar','p',str(lib),name]);
 if before!=after:changed.append(name)
assert set(changed)=={p.name for p in objects}
(out/'library.json').write_text(json.dumps(dict(path=str(lib),sha256=hashlib.sha256(lib.read_bytes()).hexdigest(),changed=changed,members=names),indent=2));print('LIBRARY_PASS',flush=True)
