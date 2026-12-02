"""Exercise upstream representation and prove why a header-only activation is rejected."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,shutil,sys,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2107-sharp-fetch');W=Path('/tmp/me1-build/t2107');W.mkdir(parents=True,exist_ok=True);R=O/'source';LOCAL='/mnt/v/masseffect/me1-sw2';UP='/home/icasula/e3-t5-f952-20261123/upstream';COMMIT='d39b9b38';a=json.loads((O/'assessment.json').read_text());commit=subprocess.check_output(['git','-C',LOCAL,'rev-parse',COMMIT],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',LOCAL,'-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2107','scripts/t1987/compile_with_receipt.py']))) as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,p)
U=O/'upstream-overlay/shader_recompiler';U.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'upstream/src/shader_recompiler/resource.h',U/'resource.h')
recipe=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2068-f2/recipe.json').read_text());template=recipe['units'][0]['command'];flags=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2068-f2/source',str(R)) for x in template[1:template.index('-MD')]];host=[x for x in flags if not x.startswith(('-mcpu=','-mtp=','-fPIE','-mno-outline-atomics','-I/opt/devkitpro'))]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
commands=[]
def run(c,name,success=True):
 commands.append(dict(label=name,command=c));(O/'commands.json').write_text(json.dumps(commands,indent=2));p=subprocess.run(c,cwd=W,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(O/(name+'.log')).write_text(p.stdout);assert (p.returncode==0)==success,(name,p.returncode,p.stdout[-1200:]);return p
bank=R/'scripts/t2107/boundary.cpp';run(['g++','-I'+str(O/'upstream-overlay'),*host,'-O1','-UNDEBUG',str(bank),'-o',str(W/'boundary')],'boundary-host-compile');p=run([str(W/'boundary')],'boundary-host-run');print(p.stdout,flush=True)
# Generated receipt binds the tested header directly to its upstream blob. The outer record
# binds the generated test translation unit to the task commit, and baseline includes to archive.
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
cmd=[template[0],'-I'+str(O/'upstream-overlay'),*flags,'-UNDEBUG','-c',str(bank),'-o',str(W/'boundary.o')]
rec,rc,stdout,stderr=compile_with_receipt(object_path=str(W/'boundary.o'),receipt_path=str(O/'boundary.receipt.json'),command=cmd,source_repo=UP,source_commit=a['upstream_commit'],generated_sources=[str(bank)],headers=[('src/shader_recompiler/resource.h',str(U/'resource.h'))]);(O/'boundary-switch-compile.log').write_text(stdout+stderr);assert rc==0,stderr[-1500:];assert rec['headers'][0]['git_blob_sha256']==sha(U/'resource.h');shutil.copy2(W/'boundary.o',O/'boundary.o');shutil.copy2(W/'boundary',O/'boundary-host')
# Positive control: the effective pre-migration tracking consumer still compiles unchanged.
source=R/'renderer/base133/base/shader_recompiler/ir/passes/resource_tracking_pass.cpp';control=[template[0],*flags,'-c',str(source),'-o',str(W/'tracking-control.o')];run(control,'tracking-control')
negative=control.copy();negative.insert(1,'-I'+str(O/'upstream-overlay'));negative[negative.index('-o')+1]=str(W/'tracking-rejected.o');p=run(negative,'header-only-consumer-rejected',False)
assert any(x in p.stdout for x in ['sharp_idx','inline_cbuf','instance_attrib','associated_image']),p.stdout[-2000:]
# Direct replacement of the flatten pass is independently checked on the actual Switch compiler.
flatten=control.copy();flatten[flatten.index('-c')+1]=str(O/'upstream/src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp');flatten[flatten.index('-o')+1]=str(W/'flatten-rejected.o');p2=run(flatten,'upstream-flatten-switch-rejected',False)
result=dict(task='T2107',status='PASS_BOUNDARY_AND_EXPECTED_REJECTION_ONLY',ready=False,production_modified=False,source_commit=commit,base_commit=a['base_commit'],upstream_commit=a['upstream_commit'],source_sha256=sha(bank),source_blob_sha256=hashlib.sha256(subprocess.check_output(['git','-C',LOCAL,'show',commit+':scripts/t2107/boundary.cpp'])).hexdigest(),native_output=(O/'boundary-host-run.log').read_text(),boundary_object_sha256=sha(O/'boundary.o'),boundary_receipt_sha256=sha(O/'boundary.receipt.json'),positive_control='existing resource_tracking_pass.cpp compiles without representation replacement',negative_controls=['old consumer rejected with upstream resource.h','unadapted upstream flatten rejected by Switch compiler'],not_accredited=['Discover -> Flatten -> Patching integration','Descriptor discovery and SSA provenance','Portable lowering of upstream offset-expression graph','All migrated consumers and cache compatibility'],notes=['The SharpFetch bank is a type-boundary test only, never evidence that constructor-only migration works.','No active renderer code was modified.','Boundary descriptor tests do not accredit caller flat-buffer bounds; preserve mapped SRT reads and add bounds to migrated readers.'])
assert result['source_sha256']==result['source_blob_sha256'];(O/'boundary.json').write_text(json.dumps(result,indent=2));print('PASS boundary, baseline consumer and expected integration rejections; ready=false',flush=True)
