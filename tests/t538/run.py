from pathlib import Path
import subprocess,os,tempfile
r=Path(__file__).resolve().parents[2];env=os.environ.copy();xx=next(Path('/home/icasula/e3-t5-f952-20261123/upstream/externals').rglob('xxhash.h')).parent;env['XXHASH_INCLUDE']=str(xx)
def run(cmd):subprocess.run(cmd,cwd=r,env=env,check=True)
with tempfile.TemporaryDirectory(prefix='t538-') as tmp:
 run(['g++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-pthread','-Irenderer/switch_videocore/include','-I'+str(xx),'tests/t538/profiles.cpp','-o',tmp+'/profiles']);run([tmp+'/profiles',tmp+'/cache'])
run(['bash','tests/t521/run.sh']);run(['bash','scripts/test_profile_session.sh'])
