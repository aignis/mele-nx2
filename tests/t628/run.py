from pathlib import Path
import subprocess,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
for flags,name in [([],"publication"),(["-fsanitize=thread","-g"],"publication-tsan")]:
 cmd=["g++","-std=c++20","-O1","-pthread","-I"+str(r/"renderer/switch_videocore/include"),str(r/"tests/t628/publication.cpp"),"-o",str(out/name)]+flags
 subprocess.run(cmd,check=True)
 with (out/(name+".log")).open("w") as f:subprocess.run([str(out/name)],stdout=f,stderr=f,check=True,timeout=60)
 print(name,"PASS",flush=True)
