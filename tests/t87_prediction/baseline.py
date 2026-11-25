from pathlib import Path
import subprocess,os,shutil,json,sys
bank=Path(sys.argv[1]);old=Path('/home/icasula/e3-t77-bank-20261125a');results={}
for frame,target in [('001','0x55c20000'),('1686','0x56420000')]:
 rd=bank/('baseline' if frame=='001' else 'baseline-menu');rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True)
 for nm in ['y','uv']:shutil.copy2(old/(nm+'.spv'),rd/(nm+'.spv'))
 env=dict(os.environ,T87_PATCH=str(rd),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'stages-swap'),'/home/icasula/e3-t5-f952-20261123/generic-'+frame+'-v1/manifest.json',target],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=240)
 a=(rd/'present-0.rgba').read_bytes();b=(old/('stages-'+frame)/'present-0.rgba').read_bytes();results[frame]={'changed_pixels':sum(a[i:i+4]!=b[i:i+4] for i in range(0,len(a),4)),'max_delta':max(abs(x-y) for x,y in zip(a,b))}
 assert a==b if frame=='001' else results[frame]['changed_pixels']<=40 and results[frame]['max_delta']<=1
(bank/'controls.json').write_text(json.dumps(results,indent=2));print(results)
