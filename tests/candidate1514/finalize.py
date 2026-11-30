from pathlib import Path
import hashlib,json,shutil,re,subprocess,datetime
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/126-real-profile-load/full-reader';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
verified={}
for name in ['126-savedata-fix','126-real-profile-load','126-jumptable-savedata-prepared','126-savedata-stat']:
 d=P/'out'/name;count=0
 for line in (d/'SHA256SUMS').read_text().splitlines():
  digest,n=line.split('  ',1);assert sha(d/n)==digest,n;count+=1
 verified[name]={'files':count,'manifest_sha256':sha(d/'SHA256SUMS')}
original=P/'out/run125-analysis/savedata-snapshot';manifest=json.loads((original/'manifest.sha256.json').read_text());files=[]
for f in manifest['files']:
 n=Path(f['remote']).relative_to('/me1/savedata');assert sha(original/n)==f['sha256']
 for folder in [O/'snapshot-copy',O/'sanitized/snapshot-copy']:assert sha(folder/n)==f['sha256']
 files.append({'path':str(n),'bytes':(original/n).stat().st_size,'sha256':f['sha256']})
assert len(files)==3
results={}
for mode,d in [('native',O),('sanitized',O/'sanitized')]:
 assert sha(d/'native.c')==sha(H/'native.c')
 r=json.loads((d/'native-result.json').read_text());assert len(r['results'])==5
 for x in r['results']:
  t=x['stdout'];assert x['rc']==0 and not x['stderr'];assert 'FULL_READER returned=1' in t and 'locks=1 unlocks=1 recursion=0' in t and 'MOUNT_RELEASE verified_unmounted=1' in t and 'temporaries_retained=0' in t
  assert 'HLE Mount2 dir=M1.GamerProfile mode=1 rc=0' in t and 'HLE Umount rc=0' in t
  if x['mode']=='real':assert 'flag53c=3 version=50' in t and 'pairs_at_250=98' in t and 'allocations=20' in t
  else:assert 'rejected=1' in t and 'allocations=0' in t
  assert 'original_profile_destructor=0 singleton_retained=1' in t
  if x['mode']=='absent':assert 'open=0 read=0 close=0 bytes=0 capacity=0' in t
  else:assert 'stat=1 open=1 read=1 close=1' in t and 'INPUT_MATCHES_PROVIDER_READ exact_bytes=1' in t
 results[mode]=r
image=Path(results['native']['image']);assert sha(image)==results['native']['image_sha256'];b=image.read_bytes()
segments={'reader':(0x161fdd0,0x1620ba3),'prepare':(0x1643620,0x1643c10),'mount-helper':(0x1643c10,0x1643d90),'allocator':(0x164a270,0x164a300),'load-caller':(0x1c59380,0x1c59d10),'path-builder':(0x1c5d310,0x1c5d620)}
code={}
for n,(start,end) in segments.items():
 code[n]={'start':hex(start),'end_exclusive':hex(end),'sha256':hashlib.sha256(b[start:end]).hexdigest()}
 d=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--start-address='+hex(start),'--stop-address='+hex(end),str(image)],text=True);(O/(n+'.dis')).write_text(d)
formats=[]
for a in [0x1e337e6,0x1e337d2,0x1e337a8,0x1e337ba,0x1e339ee]:
 end=next(i for i in range(a,a+128,2) if b[i:i+2]==b'\0\0');formats.append({'address':hex(a),'utf16':b[a:end].decode('utf-16le')})
(O/'path-formats.json').write_text(json.dumps(formats,indent=2));(O/'inventory.json').write_text(json.dumps({'snapshot_files':files,'payloads':['GamerProfile.ps4sav'],'other_career_payload_present':False,'scope':'collected snapshot only, no console inventory','static_possible_basename_formats':formats,'required_next':'Real career/slot payload plus metadata, initialized UE3 storage/selection and world/level restoration. Exact concrete career filename not established.'},indent=2))
shim=P/'out/125-indirect-savedata-prepared/candidate-inputs/sw_libc_shims.c';text=shim.read_text();i=text.index('if (str_eq(name, "sceUserServiceGetInitialUser"))');j=text.index('if (str_eq(name, "_Towctrans") ||')
(O/'helpers-reference.txt').write_text(str(shim)+' SHA256 '+sha(shim)+'\nUser ID USER=0x10000001 in effective shim.\n'+text[i:i+235]+'\n'+text[j:j+940]+'\nNative bridge source native.c separately defines working UTF16 helpers, limited formatter and host pthread mutex. No game function replaced.\n')
for n in ['native.c','native.py','RECIPE.txt','finalize.py']:
 if H/n!=O/n:shutil.copy2(H/n,O/n)
receipt={'task':'T1514 (lector completo)','delivery':str(O),'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'immutable_packages_verified':verified,'profile_sha256':next(x['sha256'] for x in files if x['path'].endswith('GamerProfile.ps4sav')),'image_sha256':sha(image),'source_sha256':sha(O/'native.c'),'provider_sha256':sha(P/'out/126-savedata-stat/source/lift_savedata.c'),'game_code_segments':code,'native':'PASS complete reader normal call/return, preparation, IO and cleanup; actual consumer','sanitizers':'PASS five processes; host provider and helpers instrumented, guest instructions uninstrumented','reader_resources':'all temporary allocations freed by original game; balanced mutex, original Umount, provider confirms no mount after return; caller buffer and lazy allocator singleton retained by design','output':'version 50, accepted, 98 pairs; 20 buffers reachable from supplied output; bank teardown, not original profile destructor','negatives':'absence, on-disk truncation and on-disk CRC corruption return normally and reject; cleanup checked','installed_state':'deserialized caller-provided record only; live UBioGamerProfile/UObject installation not executed','resume':'snapshot only contains profile, PSF and icon, no separate career/level payload; not a resumable-game proof','Horizon':'PENDING; native x86 test only. No NRO, CPU or console change.'}
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
allfiles=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS');(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in allfiles))
print('PASS full reader and cleanup; 5 native + 5 sanitized processes; original snapshot and packages intact; files',len(allfiles))
