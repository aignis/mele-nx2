import json,subprocess,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3216';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3216');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];p=json.loads((R/'out/t3211/plan.json').read_text());files={}
for row in p['units'][0]['mapping']:
 gp=row['git_path'];files[gp]=subprocess.check_output(G+['show',p['commit']+':'+gp])
gp='runtime/switch/source/t3161_joint.cpp';s=files[gp].decode();new=subprocess.check_output(G+['show','542d52a7:'+gp],text=True)
s=s.replace('extern "C" int lift_session_path','extern "C" uint64_t lift_r0v3_done3_cut_count() noexcept;\nextern "C" int lift_session_path')
a=new.index(' const uint64_t done3_cuts=');b=new.index(' bool error=',a);s=s.replace(' bool error=',new[a:b]+' bool error=')
a=s.index(' std::fprintf(f,"{\\"kind\\":\\"closed');b=s.index('\n error|=',a);na=new.index(' std::fprintf(f,"{\\"kind\\":\\"closed');nb=new.index('\n error|=',na);s=s[:a]+new[na:nb]+s[b:];assert all(x in s for x in ['lift_frame_begin(id)','lift_frame_cut(capture,cut)','lift_frame_end()','lift_capture_write_identity(f)','done3_cut_count','lift_capture_io_close(f)']);files[gp]=s.encode();gp='runtime/switch/source/t3161_joint.h';files[gp]=subprocess.check_output(G+['show','542d52a7:'+gp])
for name in ['lift_capture_exit.h','lift_capture_exit.c']:
 gp='runtime/switch/source/'+name;data=subprocess.check_output(G+['show','542d52a7:'+gp]).decode()
 if name.endswith('.h'):data=data.replace('int lift_capture_io_adopt(FILE*);','int lift_capture_io_adopt(FILE*);\nvoid lift_capture_io_fail(const char*,int);')
 else:data+='\nvoid lift_capture_io_fail(const char *stage,int cause){record_error(stage,cause);if(atomic_load(&expected)){atomic_fetch_add(&started,1);atomic_fetch_add(&finished,1);}}\n'
 files[gp]=data.encode()
 if not any(r['git_path']==gp for r in p['units'][0]['mapping']):p['units'][0]['mapping'].append(dict(git_path=gp))
parent=subprocess.check_output(G+['rev-parse','df573299'],text=True).strip();env=dict(os.environ,GIT_INDEX_FILE=str(B/'index'));subprocess.run(G+['read-tree',parent],env=env,check=True)
for gp,data in files.items():
 oid=subprocess.check_output(G+['hash-object','-w','--stdin'],input=data).decode().strip();subprocess.run(G+['update-index','--add','--cacheinfo','100644',oid,gp],env=env,check=True)
tree=subprocess.check_output(G+['write-tree'],env=env,text=True).strip();c=subprocess.check_output(G+['commit-tree',tree,'-p',parent],input='T3216 combine T3211 writer with T3213 DONE cut contract\n',text=True).strip();subprocess.run(G+['update-ref','refs/heads/e2/t3216-writer',c],check=True);p['commit']=c;(O/'plan.json').write_text(json.dumps(p,indent=2));print(c)


