from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];O=R/'out/t1082';W=Path('/mnt/v/masseffect/me1-sw2/out/t1082')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def logtext(p):
 raw=p.read_bytes();return raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
a=json.loads((O/'eligibility.json').read_text());assert sum(p['register_only_self_samples'] for p in a['profiles'])==0
assert sum(p['principal_samples'] for p in a['profiles'])==783
assert sha(W/'cfg.json')==sha(W/'exact-decoder/cfg.json')
for log in [W/'exact-decoder/host-tests.log',W/'thor-exact-tests-pass.log',O/'qemu-exact-tests.log']:
 assert 'PASS' in logtext(log),str(log)
assert sha(W/'exact-decoder/eligibility-test-arm64') in logtext(W/'thor-exact-tests-pass.log')
for name in ['eligibility.json','function-arm64.s','qemu-exact-tests.log']:shutil.copyfile(O/name,W/name)
for run in ['p01A','p02A']:
 dest=W/'evidence'/run;dest.mkdir(parents=True,exist_ok=True)
 for name in ['samples.txt','attribution.json','acquisition-sha256.json']:shutil.copyfile(W.parent/'t993'/run/name,dest/name)
for src in (R/'tests/t1082').iterdir():
 if src.is_file():shutil.copyfile(src,W/'source'/src.name)
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
assert subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True)==''
subprocess.run(['git','-C',str(R),'bundle','create',str(W/'candidate.bundle'),'8588962f..HEAD'],check=True)
files=[p for p in W.glob('*') if p.is_file() and p.name!='receipt.json']
files+=list((W/'source').glob('*'))+list((W/'evidence').glob('*/*'))
files+=[W/'exact-decoder'/n for n in ['cfg.json','host-tests.log','vet.log','decoder-sources.json','decoder.tar','eligibility-test-arm64']]
receipt=dict(task='T1082',commit=commit,branch='e1/t1082-cpp-eligibility',base='8588962f',decision=a['decision'],scope='pre-emitter rejection of first group; no C++ or CPU performance candidate',tests='15 classifier cases Windows/QEMU/Thor PASS; no translated-C++ equivalence or game gain claimed',reproduce=['powershell -File source/build.ps1 -Output NEW_ABSOLUTE_PATH','python3 tests/t1082/audit.py','python3 tests/t1082/package.py'],files={str(p.relative_to(W)):sha(p) for p in files})
(W/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PACKAGE_PASS',commit)
