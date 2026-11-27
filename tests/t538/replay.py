from pathlib import Path
import subprocess,os,re,sys,time
r=Path(__file__).resolve().parents[2];out=r/'out/t538';cache=(Path((out/'cache-last.txt').read_text()) if (out/'cache-last.txt').exists() else out/'cache') if '--second-only' in sys.argv else out/('cache-'+str(time.time_ns()))
(out/'cache-last.txt').write_text(str(cache))
env=os.environ.copy();env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',ME1_T8_CACHE_DIR=str(cache))
for attempt in ([2] if "--second-only" in sys.argv else [1,2]):
 run=out/('run-'+str(attempt));run.mkdir(exist_ok=True);(run/'userdata').mkdir(exist_ok=True);env['XDG_DATA_HOME']=str(run/'userdata');env.pop('T538_WAIT_SAVE',None)
 if attempt==1:env['T538_WAIT_SAVE']='1'
 with (run/'run.log').open('w') as log: result=subprocess.run(['timeout','120s','xvfb-run','-a',str(out/'replay'),'/home/icasula/e3-t130-bank/renders/selector-current/manifest.json','0x56420000'],cwd=run,env=env,stdout=log,stderr=subprocess.STDOUT)
 text=(run/'run.log').read_text();assert result.returncode==0,(attempt,result.returncode,text[-3000:])
 if attempt==1:assert re.search(r'vkpc_saves=[1-9]',text),text[-3000:]
 assert 'Profile generation unavailable' not in text
 if attempt==2:assert 'Loaded VkPipelineCache blob' in text
 print('REPLAY',attempt,'PASS periodic-save='+str(attempt==1)+' loaded='+str(attempt==2),flush=True)
