"""Compose the common diagnostic overlay for E2. Builds/links only; never starts the game.
python3 tests/t929/prepare.py --bank-root /home/icasula/e2-t897-equivalence --output /path/to/new/t929
Uses frozen T921 control and T926 candidate manifests, preserving both originals.
"""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from adapt import adapt
ROOT=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser();a.add_argument('--bank-root',type=Path,required=True);a.add_argument('--output',type=Path,required=True);v=a.parse_args();BANK=v.bank_root;OUT=v.output
sys.path.insert(0,str(BANK/'tests/t899'));from integrate import space
before=space();OUT.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
commands=[]
def run(cmd,log,cwd=None):
 cmd=list(map(str,cmd));commands.append(dict(command=cmd,cwd=str(cwd) if cwd else None))
 with log.open('w') as f:subprocess.run(cmd,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True)
base=BANK/'out/t899/integration-03/build';old=json.loads((base/'commands.json').read_text());make=next(x['command'] for x in old if x['name']=='host-build');link=next(x['command'] for x in old if x['name']=='seeded-link')
originals=[];outputs=[]
for label,manifest,rev in [('control',BANK/'out/t921/build.json','885e9288'),('candidate',BANK/'out/t926/candidate.json','9634bfc4')]:
 b=json.loads(manifest.read_text());assert b['t84_mode']=='passive';assert sha(b['binary'])==b['binary_sha256']
 # Only the runtime snapshot is copied. Large unchanged corpus/objects remain read-only link inputs.
 source=Path(b['project']);case=OUT/label;case.mkdir();project=case/'project';shutil.copytree(source,project)
 originals.append(dict(manifest=str(manifest),sha256=sha(manifest),binary=str(b['binary']),binary_sha256=sha(b['binary'])))
 for rel in ['runtime/bare/hle_call.h','runtime/bare/libc_shims.c','runtime/switch/source/lift_dispatch.c']:
  exact=subprocess.check_output(['git','-C',ROOT,'show',rev+':'+rel]);assert (project/rel).read_bytes()==exact,rel
 overlay=case/'overlay';adapt(source,overlay,BANK/'tests/t886/observe.c')
 for f in overlay.rglob('*'):
  if f.is_file() and f.name!='overlay.json':
   target=project/f.relative_to(overlay);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target)
 mf=project/'runtime/host/Makefile';s=mf.read_bytes().decode();s=s.replace('-DLIFT_SYNC_CHECKS%,$(EXTRA_CFLAGS))','-DLIFT_SYNC_CHECKS% -DLIFT_HLE_COUNTS%,$(EXTRA_CFLAGS))');mf.write_bytes(s.encode())
 build=case/'build';build.mkdir()
 targets=[build/(x+'.o') for x in ['lift_dispatch','sw_libc_shims','sw_trampoline']]
 cmd=[x.replace('BUILD='+str(base/'build'),'BUILD='+str(build))+' -DLIFT_HLE_COUNTS' if x.startswith('EXTRA_CFLAGS=') else x.replace('BUILD='+str(base/'build'),'BUILD='+str(build)) for x in make if x!='bench-objects']+targets
 run(cmd,case/'objects.log',project/'runtime/host')
 flags=['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread']
 run(flags+['-c',BANK/'tests/t899/capture.c','-o',case/'capture.o'],case/'capture.log')
 run(flags+['-c',project/'tests/t929/observe.c','-o',case/'observe.o'],case/'observe.log')
 run(flags+['-DLIFT_HLE_COUNTS','-I'+str(project/'runtime/switch/source'),'-c',project/'tests/t929/diagnostic.c','-o',case/'diagnostic.o'],case/'diagnostic.log')
 replace={str(base/'build'/x.name):str(x) for x in targets}
 replace.update({str(base/'perturb.o'):str(case/'observe.o'),str(base/'capture.o'):str(case/'capture.o'),str(base/'lift-host-t344'):str(case/'diagnostic-72')})
 cmd=[replace.get(x,'-Wl,-Map='+str(case/'link.map') if x.startswith('-Wl,-Map=') else x) for x in link if x!='-Wl,--wrap=hle_dispatch_frame']
 cmd.insert(cmd.index('-Wl,--start-group'),str(case/'diagnostic.o'));run(cmd,case/'link.log')
 b.update(binary=str(case/'diagnostic-72'),binary_sha256=sha(case/'diagnostic-72'),project=str(project),t923_hle_counts=1,t929_observation='common-host_shim_hit',sample_period_ns=50000000,sample_window=[30,150],original_variant=rev)
 # Original manifests may already reference T926 targets; replace by filename for changed inputs.
 byname={x.name:str(x) for x in targets};byname['perturb.o']=str(case/'observe.o');byname['capture.o']=str(case/'capture.o')
 for row in b['objects']:
  if Path(row['path']).name in byname:row['path']=byname[Path(row['path']).name]
  row['sha256']=sha(row['path'])
 b['objects'].append(dict(path=str(case/'diagnostic.o'),sha256=sha(case/'diagnostic.o')))
 b['runtime_sources']=[dict(path=str(f),sha256=sha(f)) for f in sorted(project.rglob('*')) if f.is_file()]
 (OUT/(label+'.json')).write_text(json.dumps(b,indent=2)+'\n')
 template=json.loads((BANK/'out/t926'/(label+'-command.json')).read_text())
 cmd=[b['binary'] if x==template[-1] else 'T923_HLE_COUNTS=1' if x=='T923_HLE_COUNTS=0' else x for x in template]
 cmd[-1:-1]=['-E','ME1_SAMPLE_FILE=samples.bin','-E','ME1_SAMPLE_META=timer.jsonl']
 assert 'T84_MODE=passive' in cmd and 'ME1_FAST_HLE=1' in cmd
 (OUT/(label+'-command.json')).write_text(json.dumps(cmd,indent=2)+'\n');outputs.append(dict(label=label,binary_sha256=b['binary_sha256'],manifest_sha256=sha(OUT/(label+'.json'))))
for o in originals:assert sha(o['binary'])==o['binary_sha256'] and sha(o['manifest'])==o['sha256']
(OUT/'identity.json').write_text(json.dumps(dict(status='PREPARED_NOT_EXECUTED',originals=originals,outputs=outputs,commands=commands,window=[30,150],period_ns=50000000,space_before=before,space_after=space(),limitations=['Diagnostic pair only; common bridge signature scope differs from old asymmetric wrapper scope.','Keep strict capture signatures and checkpoints; never normalize a mismatch.','Samples are observed PC counts; not attributed CPU percentages.','Record all overruns/drains and require T905 count error <=5%; coverage <=1% separately.']),indent=2)+'\n')
print('T929 READY: one diagnostic pair; originals unchanged; game not run')
