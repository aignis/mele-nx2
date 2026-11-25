from pathlib import Path
import subprocess,json,sys
r=Path(__file__).resolve().parents[2];d=r/'tests/t65_generation_pause';s=r/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rows=[]
def run(cmd,name):
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=30);(out/(name+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(command=list(map(str,cmd)),name=name,rc=q.returncode));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(name,q.returncode,flush=True);assert not q.returncode,q.stdout+q.stderr
flags=['-O2','-g','-pthread','-DLIFT_GENERATION_PAUSE','-DLIFT_SYNC_CHECKS','-I'+str(s),'-I'+str(r/'renderer/switch_videocore/include')]
for name in ['lift_generation_pause','lift_sync']:run(['gcc',*flags,'-c',s/(name+'.c'),'-o',out/(name+'.o')],name)
run(['g++','-std=c++20',*flags,d/'executor.cpp',out/'lift_generation_pause.o',out/'lift_sync.o','-o',out/'executor'],'build')
run([out/'executor'],'executor')
