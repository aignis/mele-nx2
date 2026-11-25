from pathlib import Path
import subprocess,os,sys,time,hashlib
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);src=Path(__file__).resolve().parent
player=Path('/home/icasula/e3-t86-bank/linux/BinkPlayer64');asset=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik')
assert hashlib.sha256(asset.read_bytes()).hexdigest()=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b'
subprocess.run(['clang-19','-shared','-fPIC',str(src/'rad_hook.c'),'-ldl','-o',str(bank/'hook.so')],check=True)
with (bank/'xvfb.log').open('w') as xf:
 x=subprocess.Popen(['Xvfb',':192','-screen','0','3200x1800x24','-ac','-nolisten','tcp'],stdout=xf,stderr=xf)
 try:
  time.sleep(1);env=dict(os.environ,DISPLAY=':192',LD_PRELOAD=str(bank/'hook.so'),LIBGL_ALWAYS_SOFTWARE='1',T92_RGB=str(bank/'rad-frame2.bgra'))
  with (bank/'rad.log').open('w') as f:subprocess.run([str(player),str(asset),'-a','-n'],env=env,stdout=f,stderr=f,check=True,timeout=15)
 finally:x.terminate();x.wait()
s=(bank/'rad.log').read_text();assert '2880 1620 399 3 2 10000000 333333' in s and 'SAMPLE 2 99a9cb80fab255cb' in s
assert (bank/'rad-frame2.bgra').stat().st_size==2880*1620*4
print('RAD_FRAME2_CAPTURE_OK')
