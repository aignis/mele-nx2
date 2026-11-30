from pathlib import Path
import json,hashlib,shutil,subprocess,os
R=Path(__file__).resolve().parents[1]; B=Path('/home/icasula/e2-t1214-profiler'); P=Path('/mnt/v/masseffect/me1-sw2/out/t1256'); O=R/'out/t1256-compose108'; N='108-cpu-metrics-ME1'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa'
 O.mkdir(parents=True); recipe=json.loads((P/'e2-recipe.json').read_text()); receipt=json.loads((P/'receipt.json').read_text())
 assert receipt['commit']=='da018db94f9b01da61d7502563157327d2e7d708'
 for n,v in receipt['files'].items():assert sha(P/n)==v['sha256'],n
 shutil.copytree(P,O/'e1-inputs')
 for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).symlink_to(B/'out'/n,target_is_directory=True)
 for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:
  shutil.copy2(B/n,R/n); d=O/'effective-build'/n;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(B/n,d)
 assert sha(recipe['preserve']['profiler_library'])==recipe['preserve']['profiler_library_sha256']
 subprocess.run(['python3',P/'tests/compose.py','--integration',R,'--name',N,'--package',O/'e1-inputs'],check=True)
 shutil.copy2(O/'e1-inputs/e2-objects.json',O/'objects.json')
 (O/'identity.json').write_text(json.dumps(dict(task='T1256 (metricas CPU registradas)',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',e1_commit=receipt['commit'],reference104_sha256=recipe['reference']['nro_sha256'],default_metrics=0,profiler='exact104 OFF',LTO=False,CPU_optimizations=False,FTP=False),indent=2))
 print('108 CLEAN LINK PASS',flush=True)
if __name__=='__main__':main()
