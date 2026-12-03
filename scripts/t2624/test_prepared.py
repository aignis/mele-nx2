"""Provisional OFF regression of prepared probes; not recorder acceptance."""
from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]);C=sys.argv[2];O.mkdir(parents=True,exist_ok=False);S=O/'source';S.mkdir()
archive=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',C,'runtime','renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','scripts/t2004/worker_bank.py'])
with tarfile.open(fileobj=io.BytesIO(archive))as t:t.extractall(S,filter='data')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
def run(n,cmd):
 p=subprocess.run(list(map(str,cmd)),cwd=S,capture_output=True,text=True,timeout=120);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,(p.stdout+p.stderr)[-3000:]);rows.append(dict(name=n,command=list(map(str,cmd)),log_sha256=sha(O/(n+'.log'))));print(n,'PASS',flush=True)
flags=['-std=c11','-D_POSIX_C_SOURCE=200809L','-O2','-pthread','-DLIFT_VIDEOOUT_TEST','-DLIFT_VIDEOCORE','-Iruntime/bare','-Iruntime/switch/source']
sources=['runtime/switch/test/test_async_flip.c','runtime/switch/source/lift_videoout.c','runtime/switch/source/lift_render_job.c','runtime/switch/source/lift_videocore_bridge.c']
for cc,mode in [('gcc','native'),('aarch64-linux-gnu-gcc','arm')]:
 exe=O/('off-'+mode);run('compile-'+mode,[cc,*flags,*sources,'-static','-o',exe]);run('run-'+mode,[exe]if mode=='native'else ['qemu-aarch64-static','-cpu','max',exe])
for name in ['lift_videoout','lift_equeue','lift_render_job','lift_videocore_bridge']:
 obj=O/(name+'.o');run('compile-off-'+name,['aarch64-linux-gnu-gcc',*flags,'-c','runtime/switch/source/'+name+'.c','-o',obj]);undefined=subprocess.check_output(['aarch64-linux-gnu-nm','-u',str(obj)],text=True);assert 'lift_flip_probe'not in undefined and 't2217'not in undefined
# ON syntax only: the real recorder implementation is deliberately not simulated.
for name in ['lift_videoout','lift_equeue','lift_render_job','lift_videocore_bridge']:
 run('compile-on-'+name,['aarch64-linux-gnu-gcc',*flags,'-DLIFT_FLIP_DIAGNOSTIC=1','-c','runtime/switch/source/'+name+'.c','-o',O/(name+'-on.o')])
# Existing bank extracts real CP producer, worker, ticket and destruction bodies.
script=(S/'scripts/t2004/worker_bank.py').read_text().replace("pathlib.Path('/tmp/me1-build/t2004/worker')",'pathlib.Path('+repr(str(O/'worker'))+')')
script=script.replace("cpp=r'''", "cpp='#include \\\""+str(S/'runtime/switch/source/lift_flip_probe.h')+"\\\"\\n'+r'''",1)
f=O/'worker_bank.py';f.write_text(script);run('worker-off',['python3',f,S,O])
(O/'prepared-tests.json').write_text(json.dumps(dict(commit=C,status='PASS_OFF_PREPARED_ONLY',commands=rows,limits=['Recorder connection,120-frame activation/export and ON acceptance remain pending investigator contract.','No NRO, FTP or renderer archive built.','Real runtime asynchronous flip regression and extracted CP methods; generic PM4/output controlled.']),indent=2))
