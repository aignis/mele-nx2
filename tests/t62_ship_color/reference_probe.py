
from pathlib import Path
import subprocess,json,sys,os
root=Path(sys.argv[1]);commands=json.loads((root/'commands.json').read_text());results=[]
compile=next(x['command'] for x in commands if '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith('/main.cpp'))
link=next(x['command'] for x in commands if '-o' in x['command'] and str(root/'native/replay-09') in x['command'])
source=Path('/home/icasula/e3-t8b-nodrain-native-20261123/src/main.cpp').read_text()
needle='  const auto& info=m.at("presentation");'
assert source.count(needle)==1
text=source.replace(needle,r'''
  if(const char* seed=std::getenv("T62_REFERENCE_SEED")) {
    const int value=std::atoi(seed);
    std::memset(reinterpret_cast<void*>(0x56e3ae00ULL),value,4700160);
    std::memset(reinterpret_cast<void*>(0x572b6600ULL),value,2350080);
    std::fprintf(stderr,"T62_REFERENCE_SEED value=%d Y=56e3ae00 bytes=4700160 UV=572b6600 bytes=2350080\n",value);
  }
'''+needle)
src=root/'reference-probe.cpp';src.write_text(text);obj=root/'reference-probe.o'
cmd=compile.copy();cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj)
def run(cmd,label,cwd=None,env=None):
 v=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=240);(root/(label+'.log')).write_text(v.stdout+v.stderr);results.append(dict(label=label,command=cmd,cwd=str(cwd),seed=env.get('T62_REFERENCE_SEED') if env else None,exit=v.returncode));(root/'reference-probe-commands.json').write_text(json.dumps(results,indent=2));print(label,v.returncode,flush=True);assert not v.returncode
run(cmd,'compile-reference-probe',cwd='/home/icasula/e3-t5-f952-20261123/build')
cmd=[str(obj) if c==str(root/'native/main.o') else c for c in link];binary=root/'reference-probe';cmd[cmd.index('-o')+1]=str(binary)
run(cmd,'link-reference-probe',cwd='/home/icasula/e3-t5-f952-20261123/build')
for value in [0,128]:
 d=root/('reference-seed-'+str(value));d.mkdir();(d/'user-data').mkdir()
 env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(d/'user-data'),T62_REFERENCE_SEED=str(value))
 run(['/usr/bin/xvfb-run','-a','-e',str(d/'xvfb.log'),str(binary),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],'reference-seed-'+str(value),cwd=d,env=env)
