from pathlib import Path
import subprocess,hashlib,json,datetime,shutil
D=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-object');ROOT=D.parents[2];repo=str(ROOT);commit='0e4d7bbf58be9efb7a4c2ecebbb05639a2e19a33'
git=lambda *a:subprocess.check_output(['git','-c','safe.directory='+repo,'-C',repo,*a])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((D/'verification.json').read_text());assert git('diff','--cached','--name-only').strip()==b'';assert git('rev-parse','HEAD').decode().strip()==v['checkout']['HEAD']
files={}
for p in D.iterdir():
 if p.name=='publication.json':continue
 rel=str(p.relative_to(ROOT));b=git('show',commit+':'+rel);assert b==p.read_bytes();files[rel]=sha(p)
r=dict(task='T1885',commit=commit,parent='da6dc4bc9f892a027f47ff5857095592df63259a',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),push_verified=True,remote={b:commit for b in ['e2/t1885-tso-real-object','entrega/1885-tso-real-object']},verification='Windows git push and ls-remote returned this hash for both branches',checkout_HEAD_unchanged=True,real_index_bytes_unchanged=False,real_index_before=v['checkout']['index_sha256'],real_index_after=sha(ROOT/'.git/index'),real_index_semantically_unchanged=True,index_note='Windows git status refreshed index stat cache; staged diff remains empty; original exact-byte assertion rejected and was corrected explicitly.',status_unchanged='Windows git status matches the four preexisting modified paths; no task edits',files_byte_equal_to_commit=True,files=files,publication_note='WSL push stalled and was terminated; Windows git successfully pushed both refs; original publish.py not rerun.',free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
(D/'publication.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(dict(commit=commit,push_verified=True,files=len(files),free_bytes=r['free_bytes'])))

