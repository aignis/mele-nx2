"""Package E2's isolated probe inputs. Captured states remain outside Git."""
from pathlib import Path
import argparse,subprocess,hashlib,json,shutil
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1111')
p=argparse.ArgumentParser();p.add_argument('--build',required=True);a=p.parse_args();B=Path(a.build).resolve()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();O=W/commit[:8];O.mkdir(parents=True,exist_ok=False)
for directory,source in [('switch',B/'objects/switch'),('romfs',B/'romfs'),('sources',R/'tests/t1111'),('tests',B/'tests')]:
 shutil.copytree(source,O/directory,ignore=shutil.ignore_patterns('__pycache__','corrupt-data'))
for name in ['elf-check.log','object-audit.json','core.cpp','model.h','fixtures.hpp','v_replay.s','v_adapter.s','f_replay.s','f_adapter.s','build.json','build.log','data-manifest.json']:
 shutil.copyfile(B/name,O/name)
shutil.copytree(B.with_name(B.name+'-switch-kernels')/'tests',O/'switch-kernel-tests',ignore=shutil.ignore_patterns('corrupt-data'))
shutil.copyfile(B.with_name(B.name+'-switch-kernels')/'switch-objects.json',O/'switch-objects.json')
(O/'validator-tests').mkdir()
for f in (B/'validator-tests').glob('*'):
 if f.is_file():shutil.copyfile(f,O/'validator-tests'/f.name)
shutil.copyfile(R/'scripts/check_nro.py',O/'check_nro.py')
shutil.copyfile(W.parent/'t1087/trial/summary.json',O/'parent-bank-limits.json')
subprocess.run(['git','bundle','create',str(O/'candidate.bundle'),'48a27eb8..HEAD'],cwd=R,check=True)
command=['python3',str(O/'sources/validate_results.py'),str(O/'tests/thor-results'),'--package',str(O)]
with (O/'validation.json').open('w') as f:subprocess.run(command,stdout=f,check=True)
receipt=dict(task='T1111',description='independent C++ core probe',commit=commit,branch='e1/t1111-cpp-probe',parent='48a27eb8',physical='BLOCKED awaiting E2 NRO composition and Switch2 execution/results',official_nro='NOT COMPOSED by E1',production_changes=False,ftp=False,
 e2_compose='cd /your/integration/me1 && python3 '+str(O/'sources/compose.py')+' --package '+str(O)+' --output "$PWD/t1111-'+commit[:8]+'"',
 physical_results='sdmc:/me1/probes/t1111-run-NNNNN: probe.log, 64 canonical outputs, 64 ordered-write traces, RESULT-PASS.txt or RESULT-FAIL.txt; initial 32 + 4096 mutations, eight local-core timing rounds, then 600-second independent soak',
 physical_validate='python3 '+str(O/'sources/validate_results.py')+' /retrieved/t1111-run-NNNNN --physical --package '+str(O),
 limits='No game scene or frame/FPS measurement. Snapshot corpus unchanged. Complete consumed fields, ordered writes and strict self-roundtrips, excluding Linux host scratch/platform x18. Original bank conclusions remain diagnostic. Both paths include ABI import/export; C++ includes guest adapter; verifier/coverage/guards exist only in the separately named verification objects. Time restores and verification separately; no empty-clock subtraction.',
 artifacts={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PACKAGE_PASS',O,flush=True)
