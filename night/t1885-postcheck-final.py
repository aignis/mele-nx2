from pathlib import Path
import subprocess,hashlib,json,datetime,shutil,os
D=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-object');ROOT=D.parents[2];repo=str(ROOT);commit='90b4d0653324d27da2044c12697b5c9b438eeb2d';base='da6dc4bc9f892a027f47ff5857095592df63259a';env=os.environ.copy();env['GIT_OPTIONAL_LOCKS']='0'
git=lambda *a:subprocess.check_output(['git','-c','safe.directory='+repo,'-C',repo,*a],env=env)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((D/'verification.json').read_text());files={};paths=git('diff-tree','--no-commit-id','--name-only','-r',base,commit).decode().splitlines()
for name in paths:
 p=ROOT/name;assert p.is_relative_to(D);assert p.suffix in ['.py','.json','.patch'];assert git('show',commit+':'+name)==p.read_bytes();files[name]=sha(p)
assert git('rev-parse','HEAD').decode().strip()==v['checkout_before']['HEAD'];assert git('diff','--cached','--name-only').decode()==v['checkout_before']['staged'];assert sha(v['on']['path'])==v['on']['sha256']
# Actual index bytes may be refreshed by Windows status; semantic staged state is compared too.
r=dict(task='T1885',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commit=commit,parent=base,push_verified=True,remote={b:commit for b in ['e2/t1885-tso-real-object','entrega/1885-tso-real-object']},remote_verification='Separate Windows git pushes; ls-remote returned this hash for both branches',files_byte_equal_to_commit=True,files=files,binaries_in_commit=False,corpus_generated_in_commit=False,checkout_HEAD_unchanged=True,real_index_semantically_unchanged=True,index_before=v['checkout_before']['index_sha256'],index_after=sha(ROOT/'.git/index'),real_index_bytes_unchanged=sha(ROOT/'.git/index')==v['checkout_before']['index_sha256'],status_unchanged='Same four preexisting unstaged paths by Windows git status',free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},originals_preserved=True,activation_allowed=False)
(D/'publication.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(dict(commit=commit,push_verified=True,files=len(files),index_bytes_unchanged=r['real_index_bytes_unchanged'],free_bytes=r['free_bytes'])))
