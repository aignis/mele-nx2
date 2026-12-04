"""Extract user's ISO using pinned me-nx implementation; validate every byte.

Run from Windows: python scripts/t3022/prepare.py V:/masseffect/me1-sw2
Writes only out/t3022; refuses an existing extraction destination.
"""
import hashlib, importlib.util, json, os, pathlib, shutil, sys, time

root=pathlib.Path(sys.argv[1]).resolve()
out=root/'out/t3022';dest=out/'game_root'
iso=pathlib.Path('C:/Users/halco/Desktop/MassEffect.iso')
extractor=out/'extract_iso.py'
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
assert sha(extractor)=='008393787465a133aa903c8dc28c2f89984ff68a4bd450ac290715f53308bc9f'
spec=importlib.util.spec_from_file_location('me_nx_iso',extractor)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert not dest.exists(),'Preserved extraction already exists; never overwrite it'
before=iso.stat();start=time.time()
with iso.open('rb') as f:
    base,layout=m.find_partition(f);sector,size=m.read_volume_descriptor(f,base)
    entries=list(m.walk(f,base,sector,size))
files=[(p,e) for p,e in entries if not e['is_dir']]
assert len(set(p.casefold() for p,e in entries))==len(entries),'Case-insensitive path collision'
for p,e in entries:
    m._safe_destination(str(dest),p)
    assert base+e['sector']*2048+e['size']<=before.st_size
total=sum(e['size'] for p,e in files)
free={drive:shutil.disk_usage(drive).free for drive in ['C:/',str(root.anchor)]}
assert all(v>40*1024**3 for v in free.values()),free
assert shutil.disk_usage(out).free>total+40*1024**3
(out/'iso-inventory.json').write_text(json.dumps(dict(partition_base=base,layout=layout,entries=[dict(path=p,**e) for p,e in entries]),indent=2)+'\n')
print('PREFLIGHT',len(files),'files',len(entries)-len(files),'directories',total,'bytes',free,flush=True)
# The upstream implementation opens the image rb. Reject any attempt to open
# this same path in another mode, including a future extractor regression.
import builtins
def guarded_open(path,mode='r',*args,**kw):
    if pathlib.Path(path).resolve()==iso.resolve():assert mode=='rb',mode
    return builtins.open(path,mode,*args,**kw)
m.open=guarded_open
m.extract_image(str(iso),str(dest))
actual_files={p.relative_to(dest).as_posix():p for p in dest.rglob('*') if p.is_file()}
actual_dirs={p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_dir()}
assert set(actual_files)=={p for p,e in files}
assert actual_dirs=={p for p,e in entries if e['is_dir']}
verified=[]
with iso.open('rb') as f:
    for i,(p,e) in enumerate(files,1):
        target=actual_files[p];assert target.stat().st_size==e['size']
        digest=sha(target);h=hashlib.sha256();f.seek(base+e['sector']*2048);remaining=e['size']
        while remaining:
            b=f.read(min(1048576,remaining));assert b;h.update(b);remaining-=len(b)
        assert digest==h.hexdigest(),p
        verified.append(dict(path=p,bytes=e['size'],sha256=digest))
        if i%500==0:print('VERIFIED',i,'/',len(files),flush=True)
xex=sha(dest/'default.xex')
assert xex=='4beb582540010b25032e3a51e4ce84a6fb1a9f381adddd8b2def0dc5d6bf715d'
after=iso.stat();assert (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns)
manifest=out/'files.json';manifest.write_text(json.dumps(verified,indent=2)+'\n')
receipt=dict(task='T3022',status='ALL_FILES_BYTE_VERIFIED_AGAINST_ISO',iso=str(iso),iso_bytes=before.st_size,iso_open_mode='rb',iso_stat_unchanged=True,extractor_commit='650e14ef109fb0d39bd68ba8d7af61fe459265b8',extractor_sha256=sha(extractor),files=len(files),directories=len(actual_dirs),bytes=total,xex_sha256=xex,manifest='out/t3022/files.json',manifest_sha256=sha(manifest),inventory='out/t3022/iso-inventory.json',inventory_sha256=sha(out/'iso-inventory.json'),local_root='out/t3022/game_root',remote_root_proposed='/switch/me-nx-ru-t3022/game_root',remote_nro_directory_proposed='/switch/me-nx-ru-t3022',remote_precondition='Inspect live path before transfer; never replace existing content. On conflict choose a fresh directory for BOTH NRO and game_root.',elapsed_s=time.time()-start,free_before=free,free_after={drive:shutil.disk_usage(drive).free for drive in free},ftp_connections=0)
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2),flush=True)
