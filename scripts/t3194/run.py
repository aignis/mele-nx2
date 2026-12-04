import subprocess,json,time,hashlib
from pathlib import Path
r=Path(__file__).resolve().parents[2];o=Path('/mnt/v/masseffect/me1-sw2/out/t3194')/str(time.time_ns());o.mkdir(parents=True);src=r/'runtime/switch/source';base='f8fa3c60'
for name in ['lift_frame_accounting.h','lift_joint_capture.h','lift_vc_profile.h','t3161_joint.h']:
 (o/name).write_bytes(subprocess.check_output(['git','-C','/mnt/v/masseffect/me1-sw2','show',base+':runtime/switch/source/'+name]))
p=src/'t3161_joint.cpp';(o/p.name).write_bytes(p.read_bytes())
cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(src),'-c',str(src/'lift_capture_exit.c'),'-o',str(o/'exit.o')];q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
cmd=['c++','-std=c++23','-pthread','-I'+str(o),'-I'+str(src),str(r/'scripts/t3194/fixture.cpp'),str(o/'t3161_joint.cpp'),str(o/'exit.o'),'-Wl,--wrap=fopen','-o',str(o/'fixture')];q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
cases=[]
for order in ['cp-first','main-first']:
 for mode in ['success','ENOSPC','path']:
  q=subprocess.run([str(o/'fixture'),str(o/(order+'-'+mode)),order,mode],capture_output=True,text=True);(o/(order+'-'+mode+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr;cases.append(q.stdout)
result={'status':'PASS','producer_base':base,'producer_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':cases,'limits':['Real joint-main writer; CP trio represented by three durable FILE streams','Frame accounting exporter and final HUD rendering remain owned by E1/E3; joint manifest must register them separately','No NRO, GPU or physical launcher validation']};(o/'receipt.json').write_text(json.dumps(result,indent=2));(o.parent/'latest.json').write_text(json.dumps({'receipt':str(o/'receipt.json')}));print(json.dumps(result))
