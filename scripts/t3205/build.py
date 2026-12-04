import json,subprocess,hashlib,tarfile,io,sys
from pathlib import Path
repo='/mnt/v/masseffect/me1-sw2';out=Path(repo)/'out/t3205';root=Path('/tmp/me1-build/t3205/source');root.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','-C',repo,'rev-parse','e4/t3205-main-writer'],text=True).strip()
archive=subprocess.check_output(['git','-C',repo,'archive',commit,'runtime/switch/source','renderer/base133/layers/02/t8_guest_memory.h'])
with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(root,filter='data')
source=root/'runtime/switch/source/t3161_joint.cpp';pre=json.loads((Path(repo)/'out/t3203/prelink.json').read_text());assert hashlib.sha256(source.read_bytes()).hexdigest()==pre['writer_delta']['preview_sha256']
old=json.loads((Path(repo)/'out/t3161-joint-build/t3161_joint.o.receipt.json').read_text());cmd=old['command'];cmd=[x.replace('/tmp/me1-build/t3161-joint-switch/source',str(root)).replace('/tmp/me1-build/t3161-joint-switch/objects/t3161_joint.o',str(out/'t3161_joint.o')) for x in cmd]
cmd[1:1]=['-I'+str(root/'runtime/switch/source')];dep='/tmp/me1-build/t3205/joint.d';cmd+=['-MD','-MF',dep]
wrapper=Path(repo)/'out/wt-e2-fixed/scripts/t1987/compile_with_receipt.py'
args=['python3',str(wrapper),'--object',str(out/'t3161_joint.o'),'--output-receipt',str(out/'compile.receipt.json'),'--source-repo',repo,'--source-commit',commit,'--source','runtime/switch/source/t3161_joint.cpp='+str(source),'--depfile',dep,'--depfile-repo-root',str(root)]
for h in ('lift_capture_exit.h','lift_frame_accounting.h','t3161_joint.h','lift_joint_capture.h','lift_vc_profile.h'):
 args+=['--header','runtime/switch/source/'+h+'='+str(root/'runtime/switch/source'/h)]
(out/'recipe.json').write_text(json.dumps(dict(commit=commit,E1_revision='538150b38351edc2cf224ef5380b831d668d7572',preview_sha256=pre['writer_delta']['preview_sha256'],command=args+['--']+cmd),indent=2))
r=subprocess.run(args+['--']+cmd,cwd=repo,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'build.log').write_bytes(r.stdout);print('compile rc',r.returncode);sys.exit(r.returncode)
