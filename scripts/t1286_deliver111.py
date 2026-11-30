from pathlib import Path
import json,hashlib,shutil,subprocess,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1286-compose111-corrected';N='111-imported-snapshot-ME1';D=R/'runtime/switch'/('build-'+N);DEST=Path('/mnt/v/masseffect/me1-sw2/out/t1286-compose111-corrected')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 v=json.loads((O/'validation.json').read_text());assert v['status']=='PASS';assert not DEST.exists();assert subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True)==''
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
 build=v|dict(composition_commit=commit,branch='e2/t1286-compose111-corrected',artifact_session_id=re.search(r'artifact ID=([0-9a-f]+)',(O/'check_nro.log').read_text()).group(1),review='PENDING single review')
 (O/'build.json').write_text(json.dumps(build,indent=2)+'\n');assert sha(R/'dist'/(N+'.nro'))==v['nro_sha256'];assert sha(D/(N+'-nx2.elf'))==v['elf_sha256']
 shutil.copytree(O,DEST)
 for p in [R/'dist'/(N+'.nro'),D/(N+'-nx2.elf'),D/(N+'.map')]:shutil.copy2(p,DEST/p.name)
 (DEST/'scripts').mkdir()
 for p in R.glob('scripts/t1286_*.py'):shutil.copy2(p,DEST/'scripts'/p.name)
 files={str(p.relative_to(DEST)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(DEST.rglob('*')) if p.is_file()}
 (DEST/'receipt.json').write_text(json.dumps(dict(task='T1286 (snapshot de lecturas importadas)',status='CANDIDATE_REVIEW_PENDING',composition_commit=commit,files=files,physical=False,FTP=False),indent=2)+'\n')
 (DEST/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(DEST))+'\n' for p in sorted(DEST.rglob('*')) if p.is_file()))
 for n,h in files.items():assert sha(DEST/n)==h['sha256']
 print(json.dumps(dict(delivery=str(DEST),files=len(files)+2,commit=commit,nro_bytes=(DEST/(N+'.nro')).stat().st_size,nro_sha256=v['nro_sha256'])),flush=True)
if __name__=='__main__':main()
