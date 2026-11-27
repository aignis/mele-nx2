from pathlib import Path
import subprocess,os,selectors,time,json,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
headers='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include'
c=['g++','-std=c++20','-O2','-pthread','-I'+headers,'-I'+str(r/'renderer/switch_videocore/include'),str(r/('tests/t577/'+(sys.argv[2] if len(sys.argv)>2 else 'event_probe.cpp'))),'-lvulkan','-o',str(out/'event-probe')]
p=subprocess.run(c,capture_output=True,text=True,timeout=60);(out/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0
layer=Path('/home/icasula/e3-t507-tools/root/usr');e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/'share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(layer/'lib/x86_64-linux-gnu'))
p=subprocess.Popen([str(out/'event-probe')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=e)
sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);deadline=time.monotonic()+(0.5 if os.getenv('FORCE_WATCHDOG') else 15);data=b'';released=False;timeout=False
while p.poll() is None:
 for key,_ in sel.select(.1):
  chunk=os.read(key.fd,65536);data+=chunk
  if b'B_RESET_OK' in data and not released:p.stdin.write(b'R');p.stdin.flush();released=True
 if time.monotonic()>deadline:
  if not released:p.stdin.write(b'T');p.stdin.flush();released=True;timeout=True;deadline=time.monotonic()+5
  else:p.kill();break
p.wait(timeout=5);data+=p.stdout.read();(out/'pc.log').write_bytes(data)
if os.getenv('FORCE_WATCHDOG'):
 assert timeout and p.returncode==42 and b'WATCHDOG_RELEASED_B' in data,data.decode()
 print(data.decode());sys.exit(0)
assert not timeout and p.returncode==0 and b'B_SET_OK' in data and b'VUID-' not in data and b'Validation Error' not in data,data.decode()
(out/'result.json').write_text(json.dumps({'event_gate':'PASS','external_timeout_seconds':15,'validation':'PASS','source':sys.argv[2] if len(sys.argv)>2 else 'event_probe.cpp','environment':{k:e[k] for k in ['VK_DRIVER_FILES','VK_INSTANCE_LAYERS','VK_LAYER_PATH','LD_LIBRARY_PATH']}},indent=2));print(data.decode())
