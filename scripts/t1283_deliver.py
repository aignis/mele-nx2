from t1283_compose import *
def main():
 dest=Path('/mnt/v/masseffect/me1-sw2/out/t1283-compose110');assert not dest.exists()
 val=json.loads((O/'validation.json').read_text());assert val['status']=='PASS'
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()
 dest.mkdir()
 def copy(s,d):d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(s,d);assert sha(s)==sha(d)
 for src in [R/'dist'/(N+'.nro'),D/(N+'-nx2.elf'),D/(N+'.map'),R/'dist'/(N+'.build.json')]:copy(src,dest/src.name)
 for src in O.rglob('*'):
  if src.is_file():copy(src,dest/'evidence'/src.relative_to(O))
 for src in S.rglob('*'):
  if src.is_file():copy(src,dest/'E1-t1281'/src.relative_to(S))
 for n in ['recipe.json','objects.json','validation.json']:copy(BO/n,dest/'reference107'/n)
 for n in ['receipt.json','SHA256SUMS']:copy(Path('/mnt/v/masseffect/me1-sw2/out/t1257-compose107')/n,dest/'reference107'/n)
 copy(D/'runtime_lift.o',dest/'evidence/runtime_lift.o')
 for src in (R/'scripts').glob('t1283*.py'):copy(src,dest/'scripts'/src.name)
 b=(dest/(N+'.nro')).read_bytes();identity=dict(nro_build_id=b[64:96].hex(),profiler_build_id=b[64:80].hex(),reference107_sha256=json.loads((S/'e2-recipe.json').read_text())['reference_nro_sha256'])
 receipt=dict(task='T1283 (transferencia profiler UI guest)',status='READY_FOR_SINGLE_REVIEW',task_remains_open=True,commit=commit,branch='e2/t1283-compose110',producer='/home/icasula/e1-spin-fastpath/src',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',source_commit='e17d9ff89a0cc6c74dd89a3f918e5bef2a22b16a',identity=identity,configuration=val['configuration'],validation=val,object_delta=['runtime_lift.o'],archive_delta=['profiler.c.o','switch_capture.c.o'],hooks='All 466 instrumented corpus objects and bridge.S.o unchanged against effective 107; capture.c.o unchanged',E1_evidence=dict(log='E1-t1281/adapter-qemu-1.log',UI_owner='60aac0',guest_owner='400002041c80',PF_VALID_function_0x123=411,PF_VALID_callback_0x456=1,rejections=0,lost=0,scope='QEMU with Horizon pthread shim, not physical Horizon'),physical='PENDING',FTP=False,artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in dest.iterdir() if p.is_file()})
 write(dest/'receipt.json',receipt);(dest/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(dest))+'\n' for p in sorted(dest.rglob('*')) if p.is_file()))
 print(json.dumps(receipt['artifacts'],indent=2),flush=True)
if __name__=='__main__':main()
