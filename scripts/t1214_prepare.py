from pathlib import Path
import subprocess,json,hashlib,shutil,tarfile,importlib.util,shlex,os
R=Path(__file__).resolve().parents[1];O=R/'out/t1214';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e2-t1008-nro84');D=B/'runtime/switch/build-84-object-wakes-ME1';P=Path('/mnt/v/masseffect/me1-sw2/out/t1205/switch');I=P.parents[1]/'profiler84-runtime-inputs';S=Path('/home/icasula/e2-t72-all-in-one')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(c,n,cwd=R):
 with (O/n).open('w') as f:subprocess.run([str(x) for x in c],cwd=cwd,stdout=f,stderr=f,check=True)
def main():
 recipe=json.loads((P/'e2-recipe.json').read_text());package=json.loads((P/'receipt.json').read_text());assert package['commit'].startswith('7b03bfb3')
 for n,v in package['files'].items():assert sha(P/n)==v['sha256'],n
 for n,v in recipe['inputs'].items():assert sha(v['path'])==v['sha256'],n
 run(['python3',I/'verify_inputs.py'],'certified-inputs.log')
 # Copy pinned implementation and generator only; keep runtime overlays outside tracked source paths.
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only','7b03bfb3','runtime/switch/profiler','tests/t1205'],cwd=R,text=True).splitlines()
 for name in paths:
  if name.startswith('tests/t1205/') and not (name.startswith('tests/t1205/switch/') or Path(name).name in ['transform.py','fixture.s','fixture_wrapper.S','gate.c']):continue
  f=R/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(subprocess.check_output(['git','show','7b03bfb3:'+name],cwd=R))
 for f in (P/'profiler').iterdir():assert sha(f)==sha(R/'runtime/switch/profiler'/f.name)
 for f in (P/'tests').rglob('*'):
  if f.is_file():assert sha(f)==sha(R/'tests/t1205/switch'/f.relative_to(P/'tests')),str(f)
 frozen=O/'effective84';shutil.copytree(I/'snapshot',frozen,dirs_exist_ok=True)
 source=frozen/str(S).lstrip('/');build=O/'effective84-build';build.mkdir(exist_ok=True)
 cert=json.loads((P/'tests/certified84.json').read_text())
 for name,h in cert.items():
  origin=D/name[6:] if name.startswith('build/') else S/name
  assert sha(origin)==h,name
  dest=build/name[6:] if name.startswith('build/') else source/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(origin,dest)
 for obj in ['lift_session','bare_guest_call']:
  dep=D/(obj+'.d');shutil.copy2(dep,O/(obj+'.original.d'))
  for x in dep.read_text().replace('\\\n',' ').splitlines()[0].split(':',1)[1].split():
   origin=Path(x).resolve();dest=frozen/str(origin).lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(origin,dest)
 run(['python3',R/'tests/t1205/switch/overlay.py',source,build,O/'overlay'],'overlay.log')
 # Verified original recipe, relocated to a private immutable input snapshot.
 base=json.loads((I/'receipts/runtime_lift.json').read_text())['command'];base=base[:base.index('-MF')];base=[x.replace(str(I/'snapshot'),str(frozen)) for x in base]
 def compile(src,dst,name):
  args=base+['-I'+str(R/'runtime/switch/profiler'),'-I'+str(source/'runtime/switch/source'),'-I'+str(source/'runtime/bare'),'-DPF_DEPTH=512','-DPF_RECORDS=8192','-MF',str(dst)+'.d','-c',str(src),'-o',str(dst)]
  run(args,name+'.log');return args
 spec=importlib.util.spec_from_file_location('cmp',I/'elf_compare.py');cmp=importlib.util.module_from_spec(spec);spec.loader.exec_module(cmp)
 (O/'pristine').mkdir(exist_ok=True);proof={}
 for name,obj in [('runtime/bare/guest_call.S','bare_guest_call'),('runtime/switch/source/lift_session.c','lift_session')]:
  src=source/name;dst=O/'pristine'/(obj+'.o');args=compile(src,dst,'pristine-'+obj);comparison=cmp.compare(cmp.elf(D/(obj+'.o')),cmp.elf(dst));assert comparison['status']=='PASS_NORMALIZED',(obj,comparison['material_loaded_differences'])
  proof[obj]=dict(source=name,source_sha256=sha(src),original_sha256=sha(D/(obj+'.o')),rebuilt_sha256=sha(dst),command=args,comparison=comparison)
 write(O/'helper-certification.json',proof)
 (O/'runtime').mkdir(exist_ok=True);commands={}
 for src,obj in recipe['objects'].items():commands[obj]=compile(O/'overlay'/src,O/'runtime'/obj,'compile-'+obj)
 write(O/'runtime-commands.json',commands)
 # Extract only the corrected CPU corpus; explicitly ignore obsolete archive runtime overlays.
 corpus=O/'corpus';corpus.mkdir(exist_ok=True)
 with tarfile.open(recipe['inputs']['corrected-corpus.tar.gz']['path']) as tar:
  for m in tar:
   if m.name.startswith('corrected/') and m.isfile():
    assert len(Path(m.name).parts)==2
    with tar.extractfile(m) as src:(corpus/Path(m.name).name).write_bytes(src.read())
 manifest=json.loads(Path(recipe['inputs']['corrected-manifest.json']['path']).read_text());assert len(manifest)==466
 for row in manifest:assert sha(corpus/row['name'])==row['sha256'],row['name']
 original=shlex.split(Path('/home/icasula/e2-t72-all-in-one/out/t72/switch-corpus.rsp').read_text());assert len(original)==466
 (O/'corpus.rsp').write_text('\n'.join(str(corpus/Path(x).name) for x in original)+'\n');write(O/'corpus-manifest.json',manifest)
 for name in ['lift-gen','pd3-gen','codex-imports']:
  target=R/'out'/name
  if not target.exists():target.symlink_to(B/'out'/name,target_is_directory=True)
 # Exact pre-approved library members; rebuild only the parameterized Switch adapter.
 ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';members=subprocess.check_output([ar,'t',str(P/'libguest_profiler_switch.a')],text=True).splitlines();write(O/'library-members.json',members)
 for enabled in [0,1]:
  v=O/('on' if enabled else 'off');v.mkdir(exist_ok=True)
  for member in members:(v/member).write_bytes(subprocess.check_output([ar,'p',str(P/'libguest_profiler_switch.a'),member]))
  dst=v/'switch_capture.c.o';args=base+['-I'+str(R/'runtime/switch/profiler'),'-I'+str(source/'runtime/bare'),'-DPF_DEPTH=512','-DPF_RECORDS=8192','-DPF_BUILD_ENABLE='+str(enabled),'-DPF_DELAY_SECONDS=180','-DPF_DURATION_SECONDS=45','-c',str(R/'runtime/switch/profiler/switch_capture.c'),'-o',str(dst)]
  run(args,'adapter-'+str(enabled)+'.log');run([ar,'rcs',v/'libguest_profiler_switch.a',*[v/x for x in members]],'archive-'+str(enabled)+'.log')
  write(v/'configuration.json',dict(enabled=bool(enabled),delay_seconds=180,duration_seconds=45,hz=100,depth=512,records=8192,owner='principal native-owner TLS token',label='Ocupaci?n parcial; sin CPU por funci?n ni cobertura completa',command=args,library_sha256=sha(v/'libguest_profiler_switch.a'),members={x:sha(v/x) for x in members}))
 write(O/'preparation.json',dict(status='PASS',base=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),producer_commit=package['commit'],recipe_sha256=sha(P/'e2-recipe.json'),runtime_inputs_receipt_sha256=sha(I/'receipt.json'),certification=cert,reference_nro_sha256=sha(B/'dist/84-object-wakes-ME1.nro')))
 print('PREPARE PASS helpers, five overlays, corrected corpus and OFF/ON libraries',flush=True)
if __name__=='__main__':main()
