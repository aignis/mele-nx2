from pathlib import Path
import subprocess,os,json
base=Path('/home/icasula/e2-cache-dirty-build13');e=Path('/home/icasula/e1-dirty-integration-evidence')
env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1')
results=[]
for name,binary,args,limit in [('dirty-regressions','dirty-scanner-regressions',[],120),('bink-four-frames','bink-multiframe-replay',sum(([str(base/'bink-caps'/('flip_%03d.me1cap'%i)),addr] for i,addr in [(1,'0x55c20000'),(2,'0x56420000'),(3,'0x55c20000'),(4,'0x56420000')]),[]),240)]:
 d=e/name;d.mkdir(exist_ok=True);cache=d/'clean-cache';cache.mkdir(exist_ok=True);env['XDG_DATA_HOME']=str(cache);env['ME1_T8_CACHE_DIR']=str(cache)
 cmd=['xvfb-run','-a','-e',str(d/'xvfb.log'),'-s','-screen 0 1280x720x24 -extension GLX',str(base/'native'/binary)]+args
 with (e/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=d,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=limit)
 results.append(dict(name=name,command=cmd,exit=p.returncode,timeout=limit));(e/'graphics-tests.json').write_text(json.dumps(results,indent=2)+'\n');print(name,p.returncode,flush=True);assert p.returncode==0
