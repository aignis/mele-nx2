"""Prepare paired native synthetic stress package, without accessing Thor or running QEMU."""
from pathlib import Path
import hashlib,json,subprocess,sys,shutil,datetime,re
W=Path(__file__).resolve().parents[2]
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2378'
PIN='1a8a17a6776c6c6d004d6193f3a34ef39762c1a3'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=W)
def linux(p):return str(p).replace('\\','/').replace('V:','/mnt/v')
def call(cmd,log):
 p=subprocess.run(cmd,cwd=W,capture_output=True)
 (O/log).write_bytes(p.stdout+b'\nSTDERR:\n'+p.stderr)
 assert p.returncode==0,(cmd,p.returncode,log)
 return dict(command=cmd,log=str(O/log),sha256=sha(O/log))
def main():
 O.mkdir(exist_ok=True)
 assert not (O/'launched.json').exists(),'Keep original native run immutable'
 free={d:shutil.disk_usage(d+':/').free for d in ['C','V']}
 assert min(free.values())>40*1024**3
 base=git('rev-parse','HEAD').decode().strip()
 # Record the same actual runtime inputs as the approved T2374 link.
 prior=json.loads((W/'metadata/tasks/T2374/publish-relaxed.json').read_text())
 assert sha(Path(prior['generator_executable']['path']))==prior['generator_executable']['sha256']
 direct={}
 for name,old in prior['compiled_direct_inputs'].items():
  path=Path(name)
  if 'wt-e2-fixed' not in name:continue
  rel=path.relative_to(W).as_posix();blob=git('show',base+':'+rel);raw=path.read_bytes()
  assert raw==blob or raw==blob.replace(b'\n',b'\r\n'),rel
  assert sha(path)==old['sha256'],rel
  direct[rel]=dict(sha256=sha(path),blob_sha256=hashlib.sha256(blob).hexdigest(),transform='identity' if raw==blob else 'LF->CRLF')
 before={n:sha(W/n) for n in direct}
 source=git('show',PIN+':scripts/prepare_mini.py').decode()
 rows={}
 for variant,tso in [('control',True),('relaxed',False)]:
  dest=O/variant
  s=source.replace('ROOT = Path(__file__).resolve().parent.parent',f'ROOT = Path({str(W)!r})')
  s=s.replace('ROOT / "out" / "minilift" / name','Path('+repr(str(dest))+')')
  s=s.replace('"-compile=false",','"-compile=false", "-tso='+str(tso).lower()+'",')
  prep=O/(variant+'-prepare.py');prep.write_text(s)
  generation=call([sys.executable,str(prep),'publish-relaxed'],variant+'-generation.log')
  cmd=['wsl','-d','Ubuntu','--','env','TMPDIR=/tmp/me1-build/t2378','make','-B','-C',linux(W/'tests/minilift'),'CASE=publish-relaxed','OUT='+linux(dest),'host']
  subprocess.run(['wsl','-d','Ubuntu','--','mkdir','-p','/tmp/me1-build/t2378'],check=True)
  build=call(cmd,variant+'-build.log')
  files=['guest.elf','config.mk','dispatch_gen.c','code_000.s','sw_libc_shims.c','lift/guest_image.bin','mini-publish-relaxed-host','mini-publish-relaxed-host.map']
  rows[variant]=dict(tso=tso,generation=generation,build=build,preparer_sha256=sha(prep),artifacts={n:sha(dest/n) for n in files})
  text=(dest/'code_000.s').read_text()
  rows[variant]['ordering_counts']={op:len(re.findall(r'(?m)^\s*'+op+r'\b',text)) for op in ['dmb','ldapr','stlr']}
 for name in ['guest.elf','config.mk','dispatch_gen.c','sw_libc_shims.c','lift/guest_image.bin']:
  assert rows['control']['artifacts'][name]==rows['relaxed']['artifacts'][name],name
 assert before=={n:sha(W/n) for n in direct}
 vhd=Path.home()/'AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx'
 m=dict(task='T2378',status='PREPARED_NOT_RUN_WAIT_E1_RELEASE',base=base,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes=free,vhdx_bytes=vhd.stat().st_size,preparer_commit=PIN,generator=prior['generator_executable'],runtime_inputs=direct,variants=rows,environment={'ME1_NATIVE_THREADS':'1'},rounds_per_variant=100,iterations_per_round=200000,timeout_seconds_per_round=60,limits=['Synthetic publish bank only; not THOR-2, game, 4.3 acceptance or performance','Same relaxed guest in both modes; only generator TSO selector varies','Historical T2374 control used a different SC guest; not a comparable paired baseline','Direct inputs match Git with explicit checkout conversion; global header/toolchain source-to-object provenance incomplete','Generator source-to-binary origin remains unaccredited'])
 assert sha(Path(m['generator']['path']))==m['generator']['sha256']
 m['invariants']=['payload==sequence after flag observed','ack==sequence before producer overwrites slot','200000 iterations and slot reuses per successful process','native runtime enabled; main+worker distinct TIDs; actual lift_threads/lift_sync/guest_context','control100 complete passing rounds before any relaxed execution']
 m['limits']+=['No affinity imposed; scheduler/cross-core weak-memory exposure not guaranteed','No native result yet: Thor reserved for E1; QEMU not rerun']
 m['scripts']={n:sha(W/n) for n in ['scripts/t2378/prepare.py','scripts/t2378/run.py']}
 (O/'package.json').write_text(json.dumps(m,indent=2)+'\n')
 print(m['status'],{k:v['ordering_counts'] for k,v in rows.items()})
if __name__=='__main__':main()
