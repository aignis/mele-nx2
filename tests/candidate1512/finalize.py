from pathlib import Path
import hashlib,json,shutil,struct,subprocess
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/126-savedata-stat'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
verified={}
for name in ['126-savedata-fix','126-real-profile-load','126-jumptable-savedata-prepared']:
 d=P/'out'/name;count=0
 for line in (d/'SHA256SUMS').read_text().splitlines():
  digest,n=line.split('  ',1);assert sha(d/n)==digest,n;count+=1
 verified[name]={'files':count,'manifest_sha256':sha(d/'SHA256SUMS')}
manifest=json.loads((P/'out/run125-analysis/savedata-snapshot/manifest.sha256.json').read_text())
for f in manifest['files']:
 n=Path(f['remote']).relative_to('/me1/savedata');assert sha(P/'out/run125-analysis/savedata-snapshot'/n)==f['sha256']
r=json.loads((O/'consumer/native-result.json').read_text());assert len(r['results'])==5 and all(x['rc']==0 for x in r['results'])
for x in r['results'][:2]:assert 'stat=1 open=1 read=1 close=1 bytes=2250' in x['stdout'] and 'flag53c=3 version=50' in x['stdout'] and 'pairs_at_250=98' in x['stdout']
for x in r['results'][2:4]:assert 'rejected=1' in x['stdout'] and 'stat=1 open=1 read=1 close=1' in x['stdout']
assert 'stat=1 open=0 read=0 close=0' in r['results'][4]['stdout']
assert (O/'tests.log').read_text().count('STAT_CHECK PASS')==2
objects={}
for p in (O/'objects').glob('*.o'):
 b=p.read_bytes();assert b[:4]==b'\x7fELF' and struct.unpack_from('<H',b,16)[0]==1 and struct.unpack_from('<H',b,18)[0]==183;objects[p.name]=sha(p)
assert len(objects)==3
shutil.copy2(H/'RECIPE.txt',O/'RECIPE.txt')
for n in ['package.py','native.py','native.c','statcheck.c','finalize.py','RECIPE.txt']:shutil.copy2(H/n,O/'recipe'/n)
shutil.copy2(P/'out/126-real-profile-load/consumer/reader.dis',O/'consumer/reader.dis')
rec={'task':'T1512 (stat del guardado)','delivery':str(O),'base_provider_sha256':sha(P/'out/126-savedata-fix/source/lift_savedata.c'),'delta_sha256':sha(O/'delta.patch'),'provider_sha256':sha(O/'source/lift_savedata.c'),'objects_switch_pie':objects,'immutable_packages_verified':verified,'snapshot_original_verified':True,'upstream_reference':{p.name:sha(p) for p in (O/'reference').iterdir()},'host_sanitizers':'PASS POSIX and __SWITCH__ paths','native_reader':'PASS original x86 instructions 0x162079f..0x1620a01 with supplied pathname and preallocated TArray, not entire function','consumer':'PASS actual 0x1c4ac50 -> 0x1c4c610; two fresh processes; version 50; 98 pairs','negatives':'PASS absence avoids open/read; physical truncation and CRC corruption rejected','Horizon':'PENDING; objects compiled only, no NRO linked or console accessed','limits':'Earlier reader setup and later cleanup, full UE3 profile installation, menu and resumable career not executed; native x86 is not AArch64 translation validation'}
(O/'receipt.json').write_text(json.dumps(rec,indent=2))
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in files))
print('PASS receipt; immutable packages',verified,'objects',len(objects),'delivery files',len(files))
