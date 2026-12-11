from pathlib import Path
import subprocess,json,os,shutil,sys
R=Path(__file__).resolve().parents[2];O=R/'out/t180';TARGET='18-ME1-17-cache-diagnostics';OLD=Path('/home/icasula/e2-t176-nro17');SDK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64','PATH':'/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+os.environ['PATH'],'MALLOC_ARENA_MAX':'2','T8_OVERLAY_ROOT':str(O/'overlay'),'T8_DRAIN_OVERLAY_INPUT':str(R/'scripts/t8_drain_overlay.py'),'T8_DRAIN_LIBRARY':'/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate09-library-closure/libshadps4_videocore_sw2.a'};rows=[]
def run(c,n,cwd=R):
 print(n,flush=True)
 with (O/(n+'.log')).open('w') as f:p=subprocess.run(list(map(str,c)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=n,command=list(map(str,c)),rc=p.returncode));(O/'commands.json').write_text(json.dumps(rows,indent=2));assert p.returncode==0,(n,p.returncode)
if '--resume' not in sys.argv:
 (O/'overlay').mkdir();run(['python3','-B',R/'scripts/t8_prepare_overlay.py'],'overlay')
 # Reapply17 failure records AFTER the new cache overlay and T106/OOM inputs.
 for rel in ['buffer_cache/buffer.cpp','renderer_vulkan/vk_instance.cpp']:
  dst=O/'overlay/src/video_core'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path('/home/icasula/e2-oom-library-20261124/overlay/src/video_core')/rel,dst)
 run(['python3','-B',R/'scripts/t149_vulkan_failures.py','--source',O/'overlay','--base','/home/icasula/e3-t5-f952-20261123/upstream','--output',O/'final-overlay'],'failure-overlay')
 c=json.loads(Path('/home/icasula/e2-t135-combined/out/t135/platform-command.json').read_text());flags=c[1:c.index('-c')];flags=[x.replace('/home/icasula/e2-t135-combined',str(R)).replace('/home/icasula/e1-b5-finalclose-build-20261124/include',str(O/'overlay/include')).replace('/home/icasula/e1-console-crash',str(R)) for x in flags];flags=['-I'+str(O/'final-overlay/include'),'-I'+str(R/'renderer/switch_videocore/diagnostics'),*flags]
 sources={'backend.cpp.o':R/'renderer/switch_videocore/abi/backend.cpp','src__video_core__cache_storage.cpp.o':O/'overlay/src/video_core/cache_storage.cpp','src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o':O/'final-overlay/src/video_core/renderer_vulkan/vk_pipeline_cache.cpp','src__video_core__renderer_vulkan__vk_pipeline_serialization.cpp.o':O/'overlay/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'}
 for name,src in sources.items():run([c[0],*flags,'-c',src,'-o',O/name],name)
 lib=O/'libshadps4_videocore_sw2.a';run([SDK+'ar','r',lib,*[O/n for n in sources]],'archive');run([SDK+'ranlib','-D',lib],'index')
else:rows=json.loads((O/'commands.json').read_text())
lib=O/'libshadps4_videocore_sw2.a'
if not any(x['name']=='cache-negative' and x['rc']==0 for x in rows):
 run(['g++','-std=c++23','-O2','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash','-I'+str(O/'overlay/include'),R/'renderer/switch_videocore/tests/cache_io_negative.cpp','-o',O/'cache-negative'],'cache-negative-build');run([O/'cache-negative',O/'cache-negative-files'],'cache-negative')
build=R/'runtime/switch'/('build-'+TARGET);build.mkdir(exist_ok=True);shutil.copyfile(OLD/'runtime/switch/build-17-ME1-16-scratch-diagnostic/filelist.txt',build/'filelist.txt')
cmd=['make','-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+TARGET,'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB='+str(lib),'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp'];(O/'make-command.json').write_text(json.dumps(cmd,indent=2));run(cmd,'build',R/'runtime/switch');(O/'build-exit.json').write_text(json.dumps(dict(returncode=0)));print('NRO18_BUILT',flush=True)
