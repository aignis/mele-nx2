"""Compile isolated Switch calibration objects; compilation-produced blob/dependency receipts."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2734');T=Path('/tmp/me1-build/t2734');T.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git','--git-dir='+str(R.parents[1]/'.git/worktrees'/R.name),'--work-tree='+str(R),*a])
head=git('rev-parse','HEAD').decode().strip();cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
assert shutil.disk_usage('/mnt/c').free>=40*1024**3 and shutil.disk_usage('/mnt/v').free>=40*1024**3
SNAP=O/'source';
for name in ('lift_calibration.c','lift_calibration_switch.c','lift_calibration.h','lift_session.h','lift_guest_arena.h'):
 rel='runtime/switch/source/'+name;p=SNAP/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(git('show',head+':'+rel))
layout=O/'cal_layout.h';assert layout.exists();objects=[]
for name in ('lift_calibration','lift_calibration_switch'):
 source=SNAP/'runtime/switch/source'/(name+'.c');header=source.with_name('lift_calibration.h')
 inputs=[]
 for p in (source,header):
  path=p.relative_to(SNAP).as_posix();blob=git('show',head+':'+path);assert hashlib.sha256(blob).hexdigest()==sha(p)
  inputs.append(dict(path=str(p),git_path=path,commit=head,sha256=sha(p),blob_sha256=hashlib.sha256(blob).hexdigest()))
 obj=T/(name+'.o');dep=T/(name+'.d')
 command=[cc,'-std=gnu11','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-D__SWITCH__','-D__SWITCH2__','-DLIFT_GFX=1','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-I'+str(O),'-I'+str(source.parent),'-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();p=subprocess.run(command,text=True,capture_output=True);(O/(name+'.compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 dependencies=[]
 paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
 for value in dict.fromkeys(paths):
  f=Path(value);d=dict(path=str(f),sha256=sha(f))
  if f.is_relative_to(SNAP):
   rel=f.relative_to(SNAP).as_posix();blob=git('show',head+':'+rel);d.update(commit=head,git_path=rel,blob_sha256=hashlib.sha256(blob).hexdigest());assert d['sha256']==d['blob_sha256']
  elif f==layout:d.update(generated=True,generator='scripts/t2734/layout.py',generator_commit=head,layout_manifest_sha256=sha(O/'layout.json'))
  dependencies.append(d)
 for d in inputs:assert sha(Path(d['path']))==d['sha256']
 final=O/obj.name;shutil.copyfile(obj,final)
 rec=dict(task='T2734',producer='scripts/t2734/build.py',commit=head,source_root=str(R),started_utc=start,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command=command,toolchain=dict(path=cc,sha256=sha(Path(cc)),version=subprocess.check_output([cc,'--version'],text=True).splitlines()[0]),inputs=inputs,dependencies=dependencies,object=dict(path=str(final),sha256=sha(final),bytes=final.stat().st_size),limits=['New object compile provenance only; not linked. No global inherited provenance, ISA, QEMU or physical PASS.'])
 (O/(name+'.receipt.json')).write_text(json.dumps(rec,indent=2)+'\n');objects.append(rec['object'])
(O/'objects.json').write_text(json.dumps(dict(task='T2734',commit=head,objects=objects),indent=2)+'\n');print(json.dumps(objects,indent=2))
