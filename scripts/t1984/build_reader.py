from pathlib import Path
import sys,importlib.util,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed/scripts/t1984';O=R/'out/t1984-witness-v2';C=subprocess.check_output(['git','-C',str(R),'rev-parse',sys.argv[1]],text=True).strip();name=sys.argv[2];assert name.replace('-','').isalnum()
assert not (O/name).exists()
spec=importlib.util.spec_from_file_location('receipt',W/'compile_with_receipt.py');rw=importlib.util.module_from_spec(spec);spec.loader.exec_module(rw)
dep='/tmp/me1-build/t1984/'+name+'.d';cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g',str(W/'read_state.c'),'-o',str(O/name),'-MMD','-MF',dep]
rec,rc,out,err=rw.compile_with_receipt(object_path=str(O/name),receipt_path=str(O/(name+'-receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[('scripts/t1984/read_state.c',str(W/'read_state.c'))],headers=[('scripts/t1984/decode.h',str(W/'decode.h'))],depfile=dep,depfile_repo_root=str(W.parent.parent));assert rc==0,err
for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
print('READ_OBSERVER_BUILT',name)
