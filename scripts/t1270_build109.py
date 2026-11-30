from pathlib import Path
import json,hashlib,shutil,subprocess,os
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1214-profiler');P=Path('/mnt/v/masseffect/me1-sw2/out/t1259-publication-return');O=R/'out/t1270-compose109';N='109-publication-return-ME1';D=R/'runtime/switch'/('build-'+N)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa'
 O.mkdir(parents=True);recipe=json.loads((P/'compose-recipe.json').read_text());manifest=json.loads((P/'manifest.json').read_text())
 for n,v in manifest.items():assert sha(P/n)==v['sha256'],n
 shutil.copytree(P,O/'e3-inputs');assert sha(B/'dist/104-profiler-off-ME1.nro')==recipe['reference104_sha256']
 for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).symlink_to(B/'out'/n,target_is_directory=True)
 for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:
  shutil.copy2(B/n,R/n);d=O/'effective-build'/n;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(B/n,d)
 expected=json.loads((B/'out/t1214/off/payload.json').read_text())['runtime'];D.mkdir()
 for f in (B/'runtime/switch/build-104-profiler-off-ME1').iterdir():
  if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
 assert {f.name:sha(f) for f in D.glob('*.o')}==expected
 assert sha(P/'runtime/lift_session.o')==recipe['runtime_object_sha256'];shutil.copy2(P/'runtime/lift_session.o',D/'lift_session.o')
 assert sha(O/'e3-inputs/libshadps4_videocore_sw2.a')==recipe['archive_sha256']
 prior=json.loads((B/'out/t1214/off/link-command.json').read_text());cmd=[s.replace('104-profiler-off-ME1',N) for s in prior['command']];cmd=[('VIDEOCORE_LIB='+str(O/'e3-inputs/libshadps4_videocore_sw2.a')) if s.startswith('VIDEOCORE_LIB=') else s for s in cmd]
 (O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch'),integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',recipe=recipe),indent=2))
 with (O/'run-link.log').open('w') as log:subprocess.run(cmd,cwd=R/'runtime/switch',env=os.environ|prior['env'],stdout=log,stderr=log,check=True)
 actual={f.name:sha(f) for f in D.glob('*.o')};assert actual==expected|{'lift_session.o':recipe['runtime_object_sha256']};(O/'objects.json').write_text(json.dumps(dict(reference104=expected,candidate=actual,changed=['lift_session.o']),indent=2));print('109 CLEAN LINK PASS',flush=True)
if __name__=='__main__':main()
