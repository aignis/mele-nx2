from pathlib import Path
import subprocess,json,hashlib,sys,io,tarfile
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3359';B=Path('/tmp/me1-build/t3359');S=B/'source';S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Import the frozen original include tree, retained by T1931.
frozen='scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime'
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive','9939926b',frozen])))as t:t.extractall(S,filter='data')
F=S/frozen
# Restore each selected header from its build receipt, never the modern checkout.
for receipt in [O/'base-thread-receipt.json',R/'out/t2592-thor-01/sw_libc_shims.receipt.json']:
 d=json.loads(receipt.read_text())
 for x in d['headers']:
  if x['origin']!='git':continue
  q=S/x['git_path'];q.parent.mkdir(parents=True,exist_ok=True)
  data=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(data).hexdigest()==x['sha256_before'];q.write_bytes(data)
for path in ['scripts/t3359/lift_threads.c','scripts/t3359/sw_libc_shims.c','scripts/t3359/bank.c','scripts/t1987/compile_with_receipt.py']:
 q=S/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(subprocess.check_output(G+['show',C+':'+path]))
incs=['-I'+str(S/x)for x in ['scripts/t3359','scripts/t2039',frozen+'/switch/source','runtime/switch/source','runtime/switch/savedata','runtime/bare']]+['-I'+str(R/'out/codex-imports/final')]
def run(name,cmd,timeout=60):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,(p.stdout+p.stderr)[-3500:]);print(name,'PASS',p.stdout[-500:],flush=True)
for n in ['lift_threads','sw_libc_shims']:
 obj=B/(n+'.o');src=S/('scripts/t3359/'+n+'.c');dep=B/(n+'.d')
 cmd=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH',*incs,'-c',src,'-o',obj,'-MMD','-MF',dep]
 wrap=['python3',S/'scripts/t1987/compile_with_receipt.py','--object',obj,'--output-receipt',O/(n+'.receipt.json'),'--source-repo',R,'--source-commit',C,'--source','scripts/t3359/'+n+'.c='+str(src),'--depfile',dep,'--depfile-repo-root',S,'--',*cmd]
 # Headers retain their original per-file commits; wrapper can bind unchanged blobs in C.
 run('compile-'+n,wrap)
# The production assembly context switch; bank replaces only the guest-code boundary.
asm=R/'out/t1931-thor133/objects/sw_threads_asm.o';target=B/'ctx.o';run('ctx-copy',['aarch64-linux-gnu-objcopy','--redefine-sym','call_guest_thread=unused_guest_thread',asm,target])
objects=[target,R/'out/t1931-thor133/objects/guest_context.o',R/'out/t1931-thor133/objects/guest_context_asm.o',R/'out/t2030-fast-path/linux-objects/lift_sync.o']
run('bank-build',['aarch64-linux-gnu-gcc','-static','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-ffunction-sections','-fdata-sections',*incs,S/'scripts/t3359/bank.c',*objects,'-Wl,--gc-sections','-o',B/'bank'])
for mode,args in [('off',[]),('on',['on'])]:run('bank-'+mode,['qemu-aarch64-static',B/'bank',*args])
