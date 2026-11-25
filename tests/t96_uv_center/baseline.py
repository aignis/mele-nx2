from pathlib import Path
import subprocess,os,shutil,hashlib,json,sys
bank=Path(sys.argv[1]);rd=bank/'baseline';rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True);base=Path('/home/icasula/e3-t77-bank-20261125a')
for nm in ['y','uv']:shutil.copy2(base/(nm+'.spv'),rd/(nm+'.spv'))
env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',T87_PATCH=str(rd),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'));env.pop('T96_PROBE',None)
with (rd/'replay.log').open('w') as log:subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=log,stderr=log,timeout=240,check=True)
a=(rd/'present-0.rgba').read_bytes();assert a==(base/'stages-001/present-0.rgba').read_bytes();r=dict(sha256=hashlib.sha256(a).hexdigest(),bytes=len(a),same_as_T77=True);(bank/'baseline.json').write_text(json.dumps(r,indent=2));print(r)
