from pathlib import Path
import subprocess,json,os,shutil,hashlib,traceback
R=Path(__file__).resolve().parents[2];O=R/'out/t154';OLD=Path('/home/icasula/e2-t135-combined');SDK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';TARGET='14-ME1-13-run-logs';env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64','PATH':'/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+os.environ['PATH'],'MALLOC_ARENA_MAX':'2','T8_OVERLAY_ROOT':str(O/'overlay'),'T8_DRAIN_OVERLAY_INPUT':str(R/'scripts/t8_drain_overlay.py'),'T8_DRAIN_LIBRARY':'/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate09-library-closure/libshadps4_videocore_sw2.a'};rows=[]
def run(c,n,cwd=R):
 print(n,flush=True)
 with (O/(n+'.log')).open('w') as f:p=subprocess.run(list(map(str,c)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=n,command=list(map(str,c)),cwd=str(cwd),rc=p.returncode));(O/'commands.json').write_text(json.dumps(rows,indent=2))
 assert p.returncode==0,(n,p.returncode)
try:
 (O/'overlay').mkdir(exist_ok=True)
 run(['python3','-B',R/'scripts/t8_prepare_overlay.py'],'overlay')
 # Restore the exact OOM input sources linked by 13, after T106 generation.
 for rel in ['buffer_cache/buffer.cpp','renderer_vulkan/vk_instance.cpp']:
  dst=O/'overlay/src/video_core'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path('/home/icasula/e2-oom-library-20261124/overlay/src/video_core')/rel,dst)
 run(['python3','-B',R/'scripts/t149_vulkan_failures.py','--source',O/'overlay','--base','/home/icasula/e3-t5-f952-20261123/upstream','--output',O/'final-overlay'],'vulkan-overlay')
 c=json.loads((OLD/'out/t135/platform-command.json').read_text());flags=c[1:c.index('-c')]
 flags=[x.replace('/home/icasula/e2-t135-combined',str(R)).replace('/home/icasula/e1-b5-finalclose-build-20261124/include',str(O/'overlay/include')).replace('/home/icasula/e1-console-crash',str(R)) for x in flags]
 flags=['-I'+str(O/'final-overlay/include'),'-I'+str(R/'renderer/switch_videocore/diagnostics'),*flags]
 objs=[]
 for src in sorted((O/'final-overlay/src/video_core').rglob('*.cpp')):
  name='src__video_core__'+str(src.relative_to(O/'final-overlay/src/video_core')).replace('/','__')+'.o';obj=O/name
  run([c[0],*flags,'-c',src,'-o',obj],src.stem);objs.append(obj)
 obj=O/'platform.o';run([c[0],*flags,'-c',R/'renderer/switch_videocore/platform.cpp','-o',obj],'platform');objs.append(obj)
 lib=O/'libshadps4_videocore_sw2.a';shutil.copyfile(OLD/'out/t135/libshadps4_videocore_sw2.a',lib);run([SDK+'ar','r',lib,*objs],'archive');run([SDK+'ranlib','-D',lib],'index')
 build=R/'runtime/switch'/('build-'+TARGET);build.mkdir(exist_ok=True);shutil.copyfile(OLD/'runtime/switch/build-13-ME1-09-multicore-graphics/filelist.txt',build/'filelist.txt')
 cmd=['make','-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+TARGET,'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB='+str(lib),'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp']
 run(cmd,'nro-build',R/'runtime/switch')
 (O/'build-complete.json').write_text(json.dumps(dict(status='BUILT',target=TARGET)))
except BaseException:
 (O/'build-error.json').write_text(json.dumps(dict(traceback=traceback.format_exc())));raise
