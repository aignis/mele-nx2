from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t65';out.mkdir(parents=True,exist_ok=True)
for name,src in [('queue','tests/t65/queue.cpp'),('collector','tests/t65/collector.cpp'),('hud','renderer/switch_videocore/tests/hud_measurements_test.cpp')]:
 cmd=['g++','-std=c++20','-pthread','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(r/src),'-o',str(out/name)]
 subprocess.run(cmd,check=True);p=subprocess.run([str(out/name)],capture_output=True,text=True);print(p.stdout);p.check_returncode();(r/'tests/t65/evidence'/(name+'.log')).write_text(p.stdout)
