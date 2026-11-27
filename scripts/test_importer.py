"""Actual packed GUI cancellation plus isolated atomic publication tests. No full SD regeneration."""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--delivery',required=True);p.add_argument('--dump',required=True);p.add_argument('--work',required=True);p.add_argument('--tools',required=True);a=p.parse_args()
root=Path(a.work);root.mkdir();delivery=root/'Importador á con espacios';shutil.copytree(a.delivery,delivery)
sys.path.insert(0,a.tools);import prepare_importer as m
fixture=root/'Juego á con espacios';(fixture/'ME1').mkdir(parents=True)
# Use real supported SELF bytes, reduced fixture for cancellation before package generation.
original=Path(a.dump)/'ME1/LTCG-BioGame.elf';copy=fixture/'ME1/LTCG-BioGame.elf';shutil.copyfile(original,copy)
before=hashlib.sha256(copy.read_bytes()).hexdigest()
spec={'dump':str(fixture),'result':str(root/'gui-result.json')};(root/'test.json').write_text(json.dumps(spec),encoding='utf-8')
r=subprocess.run([str(delivery/'ME1-Preparador.exe'),'--gui-test',str(root/'test.json')],cwd=root,capture_output=True,timeout=300)
assert r.returncode==0,(r.stdout,r.stderr)
report=json.loads((root/'gui-result.json').read_text(encoding='utf-8'))
assert report['target_pid'] and report['target_rc'] is not None,report
assert report['cancel_seconds']<60 and report['staging_exists'] and not report['final_exists'],report
assert all(c['rc'] is not None for c in report['children']),report
assert before==hashlib.sha256(copy.read_bytes()).hexdigest()
# Real filesystem rename checks, deliberately tiny content; not a claim of full game preparation.
small=root/'publication';small.mkdir();dump=small/'dump';dump.mkdir();(dump/'original').write_text('preserve')
source=small/'sd';source.mkdir();(source/'switch').mkdir();(source/'me1').mkdir()
first=m.publish_sd(source,dump);assert first==dump/'switch'
marker=first/'sentinel';marker.write_text('preserve')
source=small/'sd-next';source.mkdir();(source/'switch').mkdir();(source/'me1').mkdir()
second=m.publish_sd(source,dump);assert second==dump/'switch-2' and marker.read_text()=='preserve'
assert (second/'switch').is_dir() and (second/'me1').is_dir() and not source.exists()
invalid=subprocess.run([str(delivery/'ME1-Preparador.exe'),'--invalid'],capture_output=True,timeout=30)
assert invalid.returncode==2 and b'Traceback' not in invalid.stderr
report.update({'original_self_unchanged':before,'fixture_scope':'Real supported SELF; reduced ME1 contents; cancellation before imagepack completes','existing_destination':'preserved; tiny SD publication selected switch-2','atomic_publication':'same-volume rename exercised with tiny fixture','cli_error_without_traceback':True})
Path(a.delivery,'test-results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('PASS real packed GUI / embedded Python extraction / cancelled Go / staging / original hash / atomic publication / existing target')
