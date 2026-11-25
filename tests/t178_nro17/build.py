from pathlib import Path
import subprocess,json,os,shutil,traceback
R=Path(__file__).resolve().parents[2];O=R/'out/t176';TARGET='17-ME1-16-scratch-diagnostic';OLD=Path('/home/icasula/e2-t169-nro16');env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64','PATH':'/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+os.environ['PATH'],'MALLOC_ARENA_MAX':'2'}
# Apply T175 after existing16 source overlays; only tile manager is replaced.
overlay=O/'scratch-overlay'
subprocess.run(['python3','-B',str(R/'scripts/t175_scratch_failure.py'),'--source','/home/icasula/e3-t5-f952-20261123/upstream/src/video_core/texture_cache/tile_manager.cpp','--output',str(overlay)],env=env,check=True)
rows=json.loads((R/'tests/t175_scratch/evidence/commands.json').read_text());c=next(x['command'] for x in rows if any(str(z).endswith('/tile_manager-sdk.o') for z in x['command']))
c=[x.replace('/home/icasula/e1-t175-test-c/overlay',str(overlay)) for x in c];c[c.index('-c')+1]=str(overlay/'src/video_core/texture_cache/tile_manager.cpp');obj=O/'src__video_core__texture_cache__tile_manager.cpp.o';c[c.index('-o')+1]=str(obj)
(O/'tile-command.json').write_text(json.dumps(c,indent=2))
with (O/'tile-build.log').open('w') as f:subprocess.run(c,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
lib=O/'libshadps4_videocore_sw2.a';sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';subprocess.run([sdk+'ar','r',str(lib),str(obj)],check=True);subprocess.run([sdk+'ranlib','-D',str(lib)],check=True)
build=R/'runtime/switch' /('build-'+TARGET);build.mkdir(exist_ok=True);shutil.copyfile(OLD/'runtime/switch/build-16-ME1-15-session-fd/filelist.txt',build/'filelist.txt')
cmd=['make','-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+TARGET,'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1 -I/home/icasula/e2-t176-nro17/out/t176/scratch-overlay/include','VIDEOCORE_LIB='+str(O/'libshadps4_videocore_sw2.a'),'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp']
(O/'make-command.json').write_text(json.dumps(cmd,indent=2))
with (O/'build.log').open('w') as f:p=subprocess.run(cmd,cwd=R/'runtime/switch',env=env,stdout=f,stderr=subprocess.STDOUT)
(O/'build-exit.json').write_text(json.dumps(dict(returncode=p.returncode)));assert p.returncode==0
print('NRO17_BUILT',flush=True)
