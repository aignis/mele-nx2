"""Snapshot Russian Switch 2 startup and configured link; never builds dependencies."""
from pathlib import Path
import hashlib,json,subprocess,re,shlex
root=Path('/mnt/v/masseffect/me1-sw2');out=root/'out/t3021';out.mkdir(exist_ok=True)
build=Path('/home/icasula/me1-build/t3019/ru');repo=Path('/home/icasula/e3-masseffect-nx');app=repo/'out/edition-ru/app'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
run=lambda args:subprocess.check_output(args,text=True)
lines=(build/'build.ninja').read_text().splitlines();i=next(i for i,l in enumerate(lines) if 'CXX_EXECUTABLE_LINKER__masseffect_' in l)
objects=shlex.split(lines[i].split('CXX_EXECUTABLE_LINKER__masseffect_Release ',1)[1].split(' |',1)[0])
objects=[build/p for p in objects]
commands=run(['ninja','-C',str(build),'-t','commands',str(root/'out/t3019/bin/masseffect')]).splitlines()
command=next(l for l in reversed(commands) if 'aarch64-none-elf-g++' in l and ' -o ' in l)
(out/'configured-link-command.txt').write_text(command+'\n')
sources=[app/'src/main.cpp',app/'src/masseffect_app.h',app/'src/me_packaged.cpp',repo/'sdk/src/ui/runtime_switch.cpp',repo/'sdk/src/ui/windowed_app_main_switch.cpp',build/'switch.specs']
missing=[str(p) for p in objects if not p.exists()]
report={'task':'T3021','integration_base':'d756acd9ad3ba0cab0877cafb0dec3c987e0f774','repo':str(repo),'repo_commit':run(['git','-C',str(repo),'rev-parse','HEAD']).strip(),'repo_status':run(['git','-C',str(repo),'status','--porcelain']),'build':str(build),'objects':len(objects),'generated_objects':sum('masseffect_recomp.dir' in str(p) for p in objects),'missing_objects':missing,'sources':{str(p):h(p) for p in sources},'startup_objects':[str(p) for p in objects if 'startup.dir' in str(p)],'sd_layout':{'nro':'sdmc:/switch/masseffect-nx/masseffect-nx.nro','data':'sdmc:/switch/masseffect-nx/game_root','config':'sdmc:/switch/masseffect-nx/masseffect.toml'},'limits':['Static startup and path inspection; SD presence and functional boot not verified.','T3019 object provenance and archive receipt required before delivery.','QEMU game boot is not functional validation of Horizon services.'],'link_executed':False}
(out/'preflight.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['objects','generated_objects','repo_commit']}));print('missing objects:',len(missing))
