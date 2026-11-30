"""T1522 (runner ISA parametrizado): orchestrate exact126 auditors, no new rules."""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys,shutil,difflib
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('--validate-only',action='store_true');a=p.parse_args()
c=json.loads(a.config.read_text());assert c['schema']==1
src=Path(c['candidate_dir']).resolve();out=Path(c['output_dir']).resolve();uw=Path(c['unwinder_dir']).resolve()
assert out!=src and not out.is_relative_to(src) and not src.is_relative_to(out)
assert out!=D and not out.is_relative_to(D) and not D.is_relative_to(out)
assert all(c[n]==Path(c[n]).name for n in ('elf_name','nro_name','map_name'))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
# Verify installed runner/template package before using it.
for line in (D/'SHA256SUMS').read_text().splitlines():
 expected,n=line.split(None,1);assert sha(D/n)==expected,n
binding=json.loads((D/'source-binding.json').read_text())
for n,h in binding['templates'].items():assert sha(D/'templates'/n)==h,n
assert binding['templates']['audit.py']=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
i=json.loads((src/'identity-effective.json').read_text())
assert i['composition_commit']==c['composition_commit']
assert i['NRO']['sha256']==c['expected_nro_sha256']
assert i['ELF']['name']==c['elf_name'] and i['NRO']['name']==c['nro_name']
assert sha(src/c['nro_name'])==c['expected_nro_sha256'] and sha(src/c['elf_name'])==i['ELF']['sha256']
assert (src/c['map_name']).is_file()
assert subprocess.check_output(['git','-C',c['composition_worktree'],'rev-parse','HEAD'],text=True).strip()==c['composition_commit']
assert str(uw/'libgcc.a') in i['effective_archives']
if a.validate_only:print('IDENTITY PASS',c['task']);sys.exit(0)
assert not (out/'result.json').exists(),'previous result exists; use a new explicit output_dir'
out.mkdir(parents=True,exist_ok=True)
parameterization={}
def render(n,replacements):
 text=(D/'templates'/n).read_text();changes=[]
 for old,new,count in replacements:
  assert text.count(old)==count,(n,old,text.count(old),count)
  text=text.replace(old,new);changes.append(dict(old=old,new=new,count=count))
 (out/n).write_text(text)
 (out/(n+'.parameterization.diff')).write_text(''.join(difflib.unified_diff((D/'templates'/n).read_text().splitlines(True),text.splitlines(True),fromfile='126/'+n,tofile=c['task']+'/'+n)))
 parameterization[n]=dict(source_sha256=binding['templates'][n],generated_sha256=sha(out/n),substitutions=changes)
header="root=Path('/mnt/v/masseffect/me1-sw2/out'); src=root/'126-jumptable-savedata-prepared'; out=root/'126-jumptable-savedata-isa'"
newheader='root=Path('+repr(str(src.parent))+'); src=Path('+repr(str(src))+'); out=Path('+repr(str(out))+')'
render('verify.py',[(header,newheader,1),("src/'126-jumptable-savedata-ME1-nx2.elf'",'src/'+repr(c['elf_name']),1),("src/'126-jumptable-savedata-ME1.nro'",'src/'+repr(c['nro_name']),1),("'4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'",repr(c['expected_nro_sha256']),1),("'/home/icasula/e2-t1497-compose126'",repr(c['composition_worktree']),1),("root/'125-indirect-savedata-isa/audit.py'",'Path('+repr(str(D/'templates/audit.py'))+')',2),("'T1506 (ISA completa del 126)'",repr(c['task']),1)])
render('verify-unwinder.py',[(header,newheader,1),("uw=root/'t1417-unwinder-nosve'",'uw=Path('+repr(str(uw))+')',1),("src/'126-jumptable-savedata-ME1.map'",'src/'+repr(c['map_name']),1)])
render('finalize.py',[])
shutil.copy2(D/'templates/audit.py',out/'audit.py')
(out/'candidate-config.json').write_text(json.dumps(c,indent=2)+'\n')
(out/'parameterization.json').write_text(json.dumps(parameterization,indent=2)+'\n')
(out/'source-binding.json').write_text((D/'source-binding.json').read_text())
for name in ('verify.py','verify-unwinder.py','finalize.py'):
 print('RUN',name,flush=True)
 subprocess.run([sys.executable,str(out/name)],check=True)
r=json.loads((out/'result.json').read_text());assert r['status']=='PASS' and r['commit']==c['composition_commit'] and r['binding']['nro_sha256']==c['expected_nro_sha256']
print('CANDIDATE PASS',c['task'],c['expected_nro_sha256'],flush=True)
