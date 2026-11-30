from pathlib import Path
import json,subprocess,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1257';N='107-profiler-fixed-ME1';D=R/'runtime/switch'/('build-'+N);DEST=Path('/mnt/v/masseffect/me1-sw2/out/t1257-compose107')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def copy(src,dst):dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);assert sha(src)==sha(dst)
def main():
 assert not DEST.exists();validation=json.loads((O/'validation.json').read_text());assert validation['status']=='PASS'
 assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();DEST.mkdir()
 for src in [R/'dist'/(N+'.nro'),D/(N+'-nx2.elf'),D/(N+'.map'),R/'dist'/(N+'.build.json')]:copy(src,DEST/src.name)
 for src in O.rglob('*'):
  if src.is_file():copy(src,DEST/'evidence'/src.relative_to(O))
 copy(D/'lift_session.o',DEST/'evidence/lift_session.o')
 for src in (R/'scripts').glob('t1257*.py'):copy(src,DEST/'scripts'/src.name)
 for src in (R/'tests/t1257').iterdir():copy(src,DEST/'tests'/src.name)
 B=Path('/mnt/v/masseffect/me1-sw2/out/t1214-compose/on')
 for name in ['receipt.json','configuration.json','105-profiler-on-ME1.build.json','payload.json','objects.json']:copy(B/name,DEST/'reference105'/name)
 recipe=json.loads((O/'recipe.json').read_text());assert recipe['reference105_nro_sha256']=='3e49a74e96a380b920afdaa0b64617d7cf80f3dc694f1e30d87fe3b62e687425'
 receipt=dict(task='T1257 (profiler corregido 107)',status='READY_FOR_SINGLE_REVIEW',commit=commit,branch='e2/t1257-profiler107',producer='/home/icasula/e1-spin-fastpath/src',integration_base=recipe['integration_base'],reference105_nro_sha256=recipe['reference105_nro_sha256'],configuration=recipe['configuration'],changes='Remove pf_switch_failure only from diagnostic transport; retain explicit terminal failure callbacks. Delay210 from pc_bind, duration45,100Hz. Hooks and coverage unchanged.',object_delta=json.loads((O/'objects.json').read_text())['changed'],archive_delta=['switch_capture.c.o'],validation=validation,physical='PENDING',FTP=False,promotion=False,fps_claim=False,artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in DEST.iterdir() if p.is_file()})
 (DEST/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');files=sorted(p for p in DEST.rglob('*') if p.is_file());(DEST/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(DEST))+'\n' for p in files));print(json.dumps(dict(commit=commit,delivery=str(DEST),files=len(files)+1,artifacts=receipt['artifacts']),indent=2),flush=True)
if __name__=='__main__':main()
