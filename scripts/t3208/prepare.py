"""Prepare combined IO source and changed writer dependency in an isolated tree."""
import json,subprocess,hashlib,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3208';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3208');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
io='runtime/switch/source/lift_nro_io.c';p=S/io;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(G+['show','7cb1c622:'+io]));patch=subprocess.check_output(G+['diff','0a60de26^','0a60de26','--',io]);r=subprocess.run(G+['apply','--unsafe-paths','--directory='+str(S),'-'],input=patch,capture_output=True);assert r.returncode==0,r.stderr.decode()
body=p.read_bytes();assert all(x in body for x in (b'lift_frame_aux_start(1)',b'lift_frame_aux_end()',b'void lift_log_close(void)',b'lift_capture_fd_close(fd,"ring_log_close")'))
old=json.loads((R/'out/t3205/compile.receipt.json').read_text());newheader=subprocess.check_output(G+['show','7cb1c622:runtime/switch/source/lift_frame_accounting.h']);oldheader=next(h for h in old['headers'] if h.get('git_path','').endswith('/lift_frame_accounting.h'));assert hashlib.sha256(newheader).hexdigest()!=oldheader['git_blob_sha256']
unit_receipts={'lift_nro_io.o':json.loads((R/'out/t3192-build/lift_nro_io.o.receipt.json').read_text()),'t3161_joint.o':old};files={};units=[]
for name,rec in unit_receipts.items():
 mapping=[]
 for row in rec['sources']+rec['headers']:
  if row['origin']!='git':continue
  gp=row['git_path'];data=body if gp==io else newheader if gp=='runtime/switch/source/lift_frame_accounting.h' else subprocess.check_output(G+['show',row['commit']+':'+gp]);oid=subprocess.check_output(G+['hash-object','-w','--stdin'],input=data,text=False).decode().strip()
  if gp in files:assert files[gp]==oid,'conflicting shared header '+gp
  files[gp]=oid;target=S/gp;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);mapping.append(dict(git_path=gp,old_local=row['local_path'],new_local=str(target)))
 units.append(dict(member=name,receipt=rec,mapping=mapping))
parent=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip();env=dict(os.environ,GIT_INDEX_FILE=str(B/'index'));subprocess.run(G+['read-tree',parent],env=env,check=True);subprocess.run(G+['update-index','--index-info'],input=''.join('100644 '+oid+'\t'+p+'\n' for p,oid in files.items()),text=True,env=env,check=True);tree=subprocess.check_output(G+['write-tree'],env=env,text=True).strip();c=subprocess.check_output(G+['commit-tree',tree,'-p',parent],input='T3208 combine T3192 IO measurement with E4 closures and refresh joint writer frame header\n',text=True).strip();subprocess.run(G+['update-ref','refs/heads/e2/t3208-io-joint',c],check=True)
(O/'plan.json').write_text(json.dumps(dict(commit=c,units=units,IO_patch_sha256=hashlib.sha256(patch).hexdigest(),writer_frame_header_old=oldheader['git_blob_sha256'],writer_frame_header_new=hashlib.sha256(newheader).hexdigest(),overlay_untouched=True),indent=2)+'\n');print(c,flush=True)
