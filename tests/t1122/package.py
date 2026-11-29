from pathlib import Path
import argparse,subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--build',required=True);a=p.parse_args();B=Path(a.build).resolve()
assert not subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True).strip()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();O=Path('/mnt/v/masseffect/me1-sw2/out/t1122')/commit[:8];O.mkdir(parents=True,exist_ok=False)
for name in ['switch','tests'] :shutil.copytree(B/name,O/name)
for name in ['code_125.s','build.json','build.log','boot-build.json','boot-build.log','integration-validation.json']:shutil.copyfile(B/name,O/name)
for directory in ['runtime/switch/source','tests/t1122']:
 D=O/'sources'/directory;D.mkdir(parents=True,exist_ok=True)
 files=(R/directory).glob('lift_cpp_core*') if directory.endswith('source') else (R/directory).glob('*')
 for f in files:
  if f.is_file():shutil.copyfile(f,D/f.name)
for name in ['runtime/switch/source/runtime_lift.c','runtime/switch/Makefile.runtime-lift','scripts/t22_check_two_core_corpus.py']:
 dst=O/'sources'/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,dst)
subprocess.run(['git','-C',str(R),'bundle','create',str(O/'candidate.bundle'),'HEAD','^9a0fa0ba'],check=True)
subprocess.run(['git','-C',str(R),'diff','9a0fa0ba','HEAD','--output='+str(O/'candidate.patch')],check=True)
receipt=dict(task='T1122',description='experimental production C++ core',commit=commit,branch='e1/t1122-cpp-production',base='9a0fa0ba',core_parent='c152a357',physical_game='PENDING E2 composition, review, Switch2 10-minute first scene with saved telemetry; E1 retains responsibility',tests=json.loads((B/'tests/test.json').read_text()),selector='sdmc:/me1/cpu-core.txt contains cpp or arm64, optional LF. Missing/invalid selects ARM64. Read once before guest; independent of instrumentation. Changes require restart.',composition=['Apply commit to integration/me1; preserve destination GPU/runtime configuration.','Run tests/t1122/prepare_rsp.py --package <this-package> --input <destination-original-corpus.rsp> --output <new-corpus.rsp>.','Set T1122_CORPUS_RECEIPT=<new-corpus.receipt.json>, SWITCH_CORPUS_RSP=<new-corpus.rsp>, T1122_CPP_LIB=<this-package>/switch/libt1122_cpp.a; retain T701 receipt for other overlays.','Rebuild runtime_lift.o using destination flags, then clean run-link. Included runtime_lift.o only proves NRO91-flag compilation, do not transplant to a different configuration.','Verify original code_125.o is replaced exactly once, other 465 members unchanged; check_nro, review, physical comparison.','Archive selection line CPU_CORE T1122 plus scene telemetry; measure OFF overhead and CPP separately. No FPS improvement claimed.'],limits='Conservative guest acquire/release barriers retained; local replay timings are not game performance. ARM64 path default; C++ experimental only.',artifacts={str(f.relative_to(O)):hashlib.sha256(f.read_bytes()).hexdigest() for f in O.rglob('*') if f.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PACKAGE PASS',O,'files',len(receipt['artifacts']))
