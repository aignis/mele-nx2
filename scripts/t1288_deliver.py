from t1288_compose import *
def main():
 dest=Path('/mnt/v/masseffect/me1-sw2/out/t1288-compose112');assert not dest.exists();val=json.loads((O/'validation.json').read_text());assert val['status']=='PASS'
 assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip();commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();dest.mkdir()
 def copy(s,d):d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(s,d);assert sha(s)==sha(d)
 for src in [R/'dist'/(N+'.nro'),D/(N+'-nx2.elf'),D/(N+'.map'),R/'dist'/(N+'.build.json')]:copy(src,dest/src.name)
 for src in O.rglob('*'):
  if src.is_file():copy(src,dest/'evidence'/src.relative_to(O))
 for src in (R/'tests/t1288').rglob('*'):
  if src.is_file():copy(src,dest/'tests'/src.relative_to(R/'tests/t1288'))
 for src in (R/'scripts').glob('t1288*.py'):copy(src,dest/'scripts'/src.name)
 copy(R/'runtime/switch/source/lift_overlay.c',dest/'source/lift_overlay.c');copy(R/'runtime/switch/source/lift_overlay.h',dest/'source/lift_overlay.h');copy(D/'lift_overlay.o',dest/'evidence/lift_overlay.o')
 for n in ['validation.json','link-command.json','objects.json']:copy(BO/n,dest/'reference108'/n)
 for n in ['receipt.json','identity.json']:copy(Path('/mnt/v/masseffect/me1-sw2/out/t1274-compose108')/n,dest/'reference108'/n)
 b=(dest/(N+'.nro')).read_bytes();identity=dict(build_id=b[64:80].hex(),nro_build_id=b[64:96].hex())
 assert identity['build_id']!=(B/'dist'/(OLD+'.nro')).read_bytes()[64:80].hex()
 receipt=dict(task='T1288 (menu completo visible)',status='READY_FOR_REVIEW_BEFORE_FTP',commit=commit,branch='e2/t1288-overlay112',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',reference108_sha256=val['reference108_sha256'],identity=identity,cause='16-line renderer cap; CPU selected at line 17. Buffer not full; screen bounds not cause.',fix='Three rows per page and 38-byte wrapping, selected state within 16 lines and panel width',validation=val,CPU_accounting='Preserved library and runtime objects, OFF default and ON selectable',profiler='Unchanged effective 108 OFF',LTO=False,FTP=False,physical='PENDING',artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in dest.iterdir() if p.is_file()})
 write(dest/'receipt.json',receipt);(dest/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(dest))+'\n' for p in sorted(dest.rglob('*')) if p.is_file()));print(json.dumps(dict(commit=commit,identity=identity,artifacts=receipt['artifacts']),indent=2),flush=True)
if __name__=='__main__':main()
