from pathlib import Path
import json,subprocess,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e1-t427-pc-bank/t529/after');jobs=json.loads((base/'commands.json').read_text());mapping={};commands=[]
cwd='/home/icasula/e3-t5-f952-20261123/build'
for index,name,rel in [(0,'rasterizer.cpp','renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_rasterizer.cpp'),(11,'backend.cpp','renderer/switch_videocore/abi/backend.cpp')]:
 cmd=list(jobs[index]);old=cmd[cmd.index('-o')+1];mapping[old]=str(out/(name+'.o'))
 cmd[1:1]=['-I'+str(r/'renderer/switch_videocore/include'),'-MD','-MF',str(out/(name+'.d'))]
 src=r/rel
 if len(sys.argv)>2 and sys.argv[2]=='control':
  src=out/name;src.write_bytes(subprocess.check_output(['git','show','35e00341:'+rel],cwd=r))
 cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=mapping[old]
 with (out/(name+'.log')).open('w') as log:p=subprocess.run(cmd,cwd=cwd,stdout=log,stderr=log)
 commands.append(cmd);(out/'commands.json').write_text(json.dumps(commands,indent=2));print(name,p.returncode,flush=True);p.check_returncode()
stub=out/'counter.cpp';stub.write_text('extern "C" { unsigned long long t633_test_work_count; void t537_work(int){++t633_test_work_count;} }')
subprocess.run(['/usr/bin/clang++-19','-c',str(stub),'-o',str(out/'counter.o')],check=True)
link=[mapping.get(x,x) for x in jobs[-1]];link.append(str(out/'counter.o'));link[link.index('-o')+1]=str(out/'replay')
with (out/'link.log').open('w') as log:p=subprocess.run(link,cwd=cwd,stdout=log,stderr=log)
commands.append(link);(out/'commands.json').write_text(json.dumps(commands,indent=2));p.check_returncode();print('PASS link',flush=True)
