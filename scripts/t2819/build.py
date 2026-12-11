"""Build only diagnostic bridge/probe; retain corrected T2816 peers by hash."""
from pathlib import Path
import subprocess,json,sys,hashlib,shutil,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2819';B=Path('/tmp/me1-build/t2819');B.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];C=sys.argv[1];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
base=R/'out/t2806/baseline-sw_trampoline.S';src=O/'bridge.S'
subprocess.run([sys.executable,str(W/'scripts/t2819/transform.py'),str(base),str(src)],check=True)
for n in ['bank.c','registers.S']:(B/n).write_bytes(subprocess.check_output([*G,'show','e1/t2806-nzcv-spill:scripts/t2806/'+n]))
with (B/'bank.c').open('a') as f:f.write('\nconst char *me1_name_for(uint64_t s){return "fixture";}\n')
incs=['-I'+str(W/'runtime/bare'),'-I'+str(W/'runtime/switch/source')]
for mode in ['off','on']:
 defs=['-DT2819_DIAG'] if mode=='on' else []
 cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread',*incs,*defs,str(B/'bank.c'),str(B/'registers.S'),str(src),str(W/'runtime/bare/guest_context.S'),str(W/'scripts/t2819/probe.c'),'-o',str(B/mode)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'-test-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for extra in [False,True]:
  p=subprocess.run(['qemu-aarch64-static',str(B/mode)]+(['--extra'] if extra else []),env=dict(os.environ,ME1_BRIDGE_DIAG='1'),capture_output=True,text=True,timeout=80);(O/(mode+('-extra' if extra else '')+'-qemu.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stdout,p.stderr)
 print('QEMU_PASS',mode,flush=True)
for name,path,defs in [('bridge',src,['-DT2819_DIAG']),('probe',W/'scripts/t2819/probe.c',[])]:
 obj=B/(name+'.o');dep=B/(name+'.d');cmd=['aarch64-linux-gnu-gcc','-O2','-falign-functions=16','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-ffunction-sections','-fdata-sections',*defs,*incs,'-c',str(path),'-o',str(obj),'-MMD','-MF',str(dep)]
 kw=dict(generated_sources=[str(path)]) if name=='bridge' else dict(sources=[('scripts/t2819/probe.c',str(path))])
 rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,depfile=str(dep),depfile_repo_root=str(W),**kw);(O/(name+'-build.log')).write_text(out+err);assert rc==0,err;shutil.copyfile(obj,O/(name+'.o'))
(O/'build.json').write_text(json.dumps(dict(commit=C,original_bridge_sha256=sha(base),transform_sha256=sha(W/'scripts/t2819/transform.py'),transformed_sha256=sha(src),status='PARTIAL_DIAGNOSTIC',qemu=['off','on','off-extra','on-extra'],limits=['Inherited objects retained by hash; no full source-object provenance.']),indent=2))
