from pathlib import Path
import subprocess,sys,hashlib,json
exe=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
build='0123456789abcdef0123456789abcdef';base=out/'sdmc:/me1/runs'/build;base.mkdir(parents=True)
occupied=base/'00000000000000110000000000000022';occupied.write_text('PRESERVE_COLLISION\n')
p=subprocess.run([str(exe),'normal'],cwd=out,text=True,capture_output=True,timeout=10);assert p.returncode==0,(p.stdout,p.stderr)
first=out/p.stdout.splitlines()[0];assert first.name=='00000000000000110000000000000023';assert occupied.read_text()=='PRESERVE_COLLISION\n'
def snapshot(folder):return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}
old=snapshot(first)
# Two simultaneous starters with identical identity must win separate mkdirs.
children=[subprocess.Popen([str(exe),'normal'],cwd=out,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
paths=[]
for c in children:
 stdout,stderr=c.communicate(timeout=10);assert c.returncode==0,(stdout,stderr);paths.append(out/stdout.splitlines()[0])
assert len(set(paths+[first]))==3
assert snapshot(first)==old and occupied.read_text()=='PRESERVE_COLLISION\n'
print(json.dumps(dict(status='PASS',file_collision_preserved=True,concurrent_identical_starters=2,previous_run_unchanged=True,runs=[str(p) for p in [first,*paths]]),indent=2))
