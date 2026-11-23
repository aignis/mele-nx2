from pathlib import Path
import subprocess,json,shutil
out=Path('/mnt/v/masseffect/me1-sw2/out/e3-t5-ci-audit');out.mkdir(exist_ok=True)
packages='clang-19 libc++-19-dev libc++abi-19-dev mold build-essential libx11-dev libxext-dev libwayland-dev libdecor-0-dev libxkbcommon-dev libglfw3-dev libgles2-mesa-dev libfuse2 libasound2-dev libpulse-dev libopenal-dev libudev-dev libxcursor-dev libxi-dev libxss-dev libxtst-dev libxrandr-dev libxfixes-dev uuid-dev ninja-build cmake ccache pkg-config git wget ca-certificates'.split()
results=[]
for p in packages:
 r=subprocess.run(['dpkg-query','-s',p],capture_output=True,text=True)
 installed=r.returncode==0 and 'Status: install ok installed' in r.stdout
 policy=subprocess.run(['apt-cache','policy',p],capture_output=True,text=True)
 results.append(dict(package=p,installed=installed,policy=policy.stdout))
missing=[e['package'] for e in results if not e['installed']]
(out/'packages.json').write_text(json.dumps(results,indent=2))
cmd=['apt-get','-s','install',*missing]
r=subprocess.run(cmd,capture_output=True,text=True)
(out/'simulation.log').write_text(r.stdout+r.stderr)
(out/'result.json').write_text(json.dumps(dict(missing=missing,command=cmd,exit=r.returncode,tools={x:shutil.which(x) for x in ['clang++','clang++-19','cmake','ninja','ccache','pkg-config']},home=str(Path.home())),indent=2))
print(json.dumps(dict(missing=missing,simulation_exit=r.returncode)));print((r.stdout+r.stderr)[-7000:])
print(subprocess.check_output(['findmnt','-T',str(Path.home()),'-no','FSTYPE,TARGET'],text=True))
