from pathlib import Path
import json,subprocess,os,shutil,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t135';env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64','PATH':'/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+os.environ['PATH'],'MALLOC_ARENA_MAX':'2','T8_OVERLAY_ROOT':str(o/'overlay'),'T8_DRAIN_OVERLAY_INPUT':str(r/'scripts/t8_drain_overlay.py'),'T8_DRAIN_LIBRARY':'/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate09-library-closure/libshadps4_videocore_sw2.a'};(o/'overlay').mkdir(exist_ok=True);rows=[]
def run(cmd,name,cwd=None):
 print(name,flush=True)
 with (o/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=list(map(str,cmd)),cwd=str(cwd),rc=p.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2));assert p.returncode==0,name
run(['python3','-B',str(r/'scripts/t8_prepare_overlay.py')],'overlay')
cmd=json.loads((o/'platform-command.json').read_text());run(cmd,'platform-build')
lib=o/'libshadps4_videocore_sw2.a';run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(lib),str(o/'platform.o')],'archive');run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ranlib','-D',str(lib)],'index')
target='13-ME1-09-multicore-graphics';build=r/'runtime/switch'/('build-'+target);build.mkdir(exist_ok=True);shutil.copyfile('/home/icasula/e1-t100-six-core-nro/runtime/switch/build-11-ME1-09-six-core-t100/filelist.txt',build/'filelist.txt')
cmd=['make','-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+target,'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB='+str(lib),'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp']
(o/'make-argv.json').write_text(json.dumps(cmd));run(cmd,'nro-build',r/'runtime/switch');print('NRO13_READY',flush=True)
