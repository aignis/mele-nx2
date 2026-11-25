from pathlib import Path
import subprocess,json,os,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t219';TARGET='21-ME1-19-adaptive-growth';OLD=Path('/home/icasula/e2-t180-nro18');env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64','PATH':'/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+os.environ['PATH'],'MALLOC_ARENA_MAX':'2'}
cmd=['python3','-B',R/'scripts/t209_build_library.py','--source',Path('/home/icasula/e2-t200-nro19/out/t200/library/overlay'),'--base-manifest',Path('/home/icasula/e2-t200-nro19/out/t200/library/manifest.json'),'--archive',Path('/home/icasula/e2-t200-nro19/out/t200/library/libshadps4_videocore_sw2.a'),'--output',O/'library']
(O/'library-command.json').write_text(json.dumps(list(map(str,cmd)),indent=2))
with (O/'library.log').open('w') as f:subprocess.run(list(map(str,cmd)),env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
print('LIBRARY21_READY',flush=True)
build=R/'runtime/switch'/('build-'+TARGET);build.mkdir();shutil.copyfile(OLD/'runtime/switch/build-18-ME1-17-cache-diagnostics/filelist.txt',build/'filelist.txt')
cmd=['make','-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+TARGET,'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB='+str(O/'library/libshadps4_videocore_sw2.a'),'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp'];(O/'make-command.json').write_text(json.dumps(cmd,indent=2))
with (O/'build.log').open('w') as f:p=subprocess.run(cmd,cwd=R/'runtime/switch',env=env,stdout=f,stderr=subprocess.STDOUT)
(O/'build-exit.json').write_text(json.dumps(dict(returncode=p.returncode)));assert p.returncode==0;print('NRO21_BUILT',flush=True)
