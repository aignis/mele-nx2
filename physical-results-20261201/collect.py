import pathlib,json,datetime,runpy,zipfile,traceback
O=pathlib.Path(r'V:\masseffect\me1-sw2\out\physical-results-20261201');T=runpy.run_path(r'V:\masseffect\me1-sw2\tools\sw2_ftp');receipt=json.loads((O/'receipt.json').read_text())
def save():(O/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
for name,remote,build in [('profile','/me1/runs/33be16f019aae85e1aeb884a8c1b3127','33be16f019aae85e1aeb884a8c1b3127'),('probe','/switch/cpu132',None),('game133','/me1/runs/0a0188029f3b5ef2f4e10a360d589b1f','0a0188029f3b5ef2f4e10a360d589b1f')]:
 b=dict(name=name,remote=remote,build=build,hito=67 if name=='profile' else 13,status='COLLECTING',files=[],runs=[],started=datetime.datetime.now().isoformat());receipt['batches'].append(b);save();base=O/name;local=base.joinpath(*remote.strip('/').split('/'));print('BATCH',name,remote,flush=True)
 try:
  with T['ftp_connect']('192.168.1.36',5000,15) as ftp:
   b['port']=ftp.port;T['download_tree'](ftp,remote,local,b['files']);save()
   runs=sorted(set(f['remote'][len(remote)+1:].split('/')[0] for f in b['files'] if 'local' in f)) if build else ['cpu132']
   for run in runs:
    path=remote+'/'+run if build else remote;subset=[f for f in b['files'] if f['remote'].startswith(path+'/')];r=dict(run=run,remote=path,files=len(subset),stable=False)
    try:T['verify_inventory'](ftp,path,subset);r['stable']=True
    except Exception as e:r['stability_error']=str(e)
    r['complete']=bool(subset) and all(f.get('complete') and f.get('verified') for f in subset);b['runs'].append(r);save()
  for f in b['files']:
   if 'local' in f and f.get('complete'):
    p=pathlib.Path(f['local']);f['local_reverified']=p.stat().st_size==f['bytes'] and T['sha256_file'](p)==f['sha256'];assert f['local_reverified']
  b['status']='COLLECTED' if b['files'] and all(f.get('complete') and f.get('verified') for f in b['files']) else 'PARTIAL';b['stable']=bool(b['runs']) and all(r['stable'] for r in b['runs'])
 except Exception as e:b.update(status='ERROR',error=f'{type(e).__name__}: {e}');print('ERROR',b['error'],flush=True)
 base.mkdir(exist_ok=True,parents=True);(base/'manifest.sha256.json').write_text(json.dumps(b,indent=2),encoding='utf-8')
 archive=O/(name+'.zip')
 with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
  for p in base.rglob('*'):
   if p.is_file():z.write(p,str(p.relative_to(base)))
 b.update(local=str(local),zip=str(archive),zip_bytes=archive.stat().st_size,zip_sha256=T['sha256_file'](archive),finished=datetime.datetime.now().isoformat());save();print('PUBLISHED',name,b['status'],'stable',b.get('stable'),'files',len(b['files']),'path',local,flush=True)
receipt.update(status='COLLECTED' if all(b['status']=='COLLECTED' for b in receipt['batches']) else 'PARTIAL',finished=datetime.datetime.now().isoformat());save();print('DONE',receipt['status'],flush=True)
