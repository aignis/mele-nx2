from pathlib import Path
import json,hashlib,shutil,subprocess
R=Path(__file__).resolve().parents[1];O=R/'out/t1274-compose108';N='108-cpu-metrics-ME1';D=R/'runtime/switch'/('build-'+N);B=Path('/home/icasula/e2-t1214-profiler');DEST=Path('/mnt/v/masseffect/me1-sw2/out/t1274-compose108')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 prior=Path('/home/icasula/e2-t1256-compose108');a={p.name:sha(p) for p in D.glob('*.o')};b={p.name:sha(p) for p in (prior/'runtime/switch/build-108-cpu-metrics-ME1').glob('*.o')};assert sorted(n for n in a if a[n]!=b[n])==['lift_overlay.o']
 assert sha(O/'e1-inputs/candidate/libregistered_cpu.a')==sha(prior/'out/t1256-compose108/e1-inputs/candidate/libregistered_cpu.a')
 assert 'M\u00e9tricas CPU'.encode() in (D/(N+'-nx2.elf')).read_bytes()
 (O/'delta108.json').write_text(json.dumps(dict(changed=['lift_overlay.o'],all_other_objects_identical=True,metrics_archive_identical=True,reference108_sha256=sha(prior/'dist'/(N+'.nro')),correction_commit='6c47afde12b6fdfecbc32e11df6ddc0bc669bb9c'),indent=2))
 v=json.loads((O/'validation.json').read_text());assert v['status']=='PASS';assert not DEST.exists()
 old=json.loads((B/'out/t1214/off/payload.json').read_text());assert {Path(p).name:h for p,h in v['corpus'].items()}=={x['name']:x['sha256'] for x in old['corpus']}
 # Bind final products and record the effective command independently of build stdout.
 recipe=json.loads((B/'out/t1214/off/link-command.json').read_text());recipe['command']=[x.replace('104-profiler-off-ME1',N) for x in recipe['command']];recipe['command']=[x+' '+str(O/'e1-inputs/candidate/libregistered_cpu.a') if x.startswith('T1214_PROFILER_LIB=') else x for x in recipe['command']];recipe['cwd']=str(R/'runtime/switch');(O/'link-command.json').write_text(json.dumps(recipe,indent=2))
 assert sha(R/'dist'/(N+'.nro'))==v['nro_sha256'];assert sha(D/(N+'-nx2.elf'))==v['elf_sha256']
 (O/'build.json').write_text(json.dumps(v|dict(task='T1274 (selector CPU visible)',composition_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),correction_commit='6c47afde12b6fdfecbc32e11df6ddc0bc669bb9c'),indent=2))
 shutil.copytree(O,DEST)
 for p in [R/'dist'/(N+'.nro'),D/(N+'-nx2.elf'),D/(N+'.map')]:shutil.copy2(p,DEST/p.name)
 shutil.copytree(R/'scripts',DEST/'scripts',ignore=shutil.ignore_patterns('*'),dirs_exist_ok=True)
 for p in R.glob('scripts/t1274_*.py'):shutil.copy2(p,DEST/'scripts'/p.name)
 files={str(p.relative_to(DEST)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(DEST.rglob('*')) if p.is_file()}
 (DEST/'receipt.json').write_text(json.dumps(dict(task='T1256 (metricas CPU registradas)',status='CANDIDATE_REVIEW_PENDING',files=files,physical=False,FTP=False),indent=2))
 (DEST/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(DEST))+'\n' for p in sorted(DEST.rglob('*')) if p.is_file()))
 for p in DEST.rglob('*'):
  if p.is_file() and str(p.relative_to(DEST)) in files:assert sha(p)==files[str(p.relative_to(DEST))]['sha256']
 print(json.dumps(dict(delivery=str(DEST),files=len(files)+2,nro_bytes=(DEST/(N+'.nro')).stat().st_size,nro_sha256=v['nro_sha256'])),flush=True)
if __name__=='__main__':main()
