from pathlib import Path
import hashlib,json,subprocess,shutil,struct,sys,tempfile
H=Path(__file__).resolve().parent
P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/126-real-profile-load';O.mkdir(exist_ok=True)
SRC=P/'out/run125-analysis/savedata-snapshot';C=P/'out/126-savedata-fix';S=C/'source'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='manifest.sha256.json'}
def verify_candidate():
 for line in (C/'SHA256SUMS').read_text().splitlines():
  digest,name=line.split('  ',1);assert sha(C/name)==digest,name
 return sha(C/'SHA256SUMS')
original=manifest(SRC);before=verify_candidate();assert len(original)==3
expected={'GamerProfile.ps4sav':(2250,'33c80886d864dc8d69a011ba578bb4b016f9f4f1364c122a7d6f0f9a38ecb8d7'),'sce_sys/param.sfo':(1596,'e914379cd14022b345aa1ad2318055ddd1b95dae1b3a78501c3ca570eac14478'),'sce_sys/icon0.png':(52866,'8587a9e861334d1acd4a0f359f4c40ce12f722bf8c6b91a9874c862835dc56aa')}
for name,(size,digest) in expected.items():assert original['268435457/M1.GamerProfile/'+name]==dict(bytes=size,sha256=digest)
(O/'original-manifest.json').write_text(json.dumps(original,indent=2))
shutil.copytree(SRC,O/'input-copy',dirs_exist_ok=True);assert manifest(O/'input-copy')==original
for n in ['load.c','run.py','RECIPE.txt']:
 dest=O/'recipe'/n;dest.parent.mkdir(exist_ok=True)
 if (H/n).resolve()!=dest.resolve():shutil.copy2(H/n,dest)
commands=[];logs=[]
def run(c):
 commands.append(c);r=subprocess.run(c,capture_output=True,text=True);logs.append('COMMAND '+str(c)+'\n'+r.stdout+r.stderr)
 (O/'tests.log').write_text('\n'.join(logs));assert r.returncode==0,r.stderr
 return r.stdout
flags=['-O1','-g','-pthread','-fsanitize=address,undefined','-fno-pie']
results={}
with tempfile.TemporaryDirectory(prefix='t1500-build-') as tmp:
 T=Path(tmp)
 for n in ['lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
  run(['g++','-std=c++23',*flags,'-I'+str(S/'psf_upstream'),'-c',str(S/n),'-o',str(T/(Path(n).stem+'.o'))])
 run(['gcc','-std=gnu11',*flags,'-I'+str(S),'-c',str(H/'load.c'),'-o',str(T/'load.o')])
 for backend in ['posix','switch']:
  defs=['-D__SWITCH__'] if backend=='switch' else []
  run(['gcc','-std=gnu11',*flags,*defs,'-c',str(S/'lift_savedata.c'),'-o',str(T/'provider.o')])
  exe=T/'load';run(['g++',*flags,'-no-pie',str(T/'provider.o'),str(T/'load.o'),str(T/'lift_savedata_psf.o'),str(T/'psf.o'),'-o',str(exe)])
  work=O/('work-copy-'+backend);shutil.copytree(O/'input-copy',work,dirs_exist_ok=True);out=O/('readback-'+backend);out.mkdir(exist_ok=True)
  run([str(exe),str(work),str(out)])
  for name,output in [('GamerProfile.ps4sav','profile-readback.bin'),('sce_sys/param.sfo','psf-readback.bin'),('sce_sys/icon0.png','icon-readback.bin')]:assert sha(out/output)==expected[name][1]
  assert (out/'search-param.bin').read_bytes()==(out/'mounted-param.bin').read_bytes()
  blocks,free=struct.unpack_from('<QQ',(out/'search-info.bin').read_bytes());assert 0<=free<=blocks
  assert manifest(work)==original
  results[backend]=dict(io='PASS',profile_bytes=2250,psf_bytes=1596,icon_bytes=52866,blocks=blocks,free_blocks=free,readonly=True,remounts=2,profile_sha256=sha(out/'profile-readback.bin'),copy_unchanged=True)
# Independent PSF extraction checks metadata actually returned by upstream codec.
b=(O/'input-copy/268435457/M1.GamerProfile/sce_sys/param.sfo').read_bytes();assert b[:4]==b'\0PSF';version,key,data,count=struct.unpack_from('<4I',b,4);values={}
for i in range(count):
 k,fmt,n,cap,d=struct.unpack_from('<HHIII',b,20+16*i);name=b[key+k:b.index(0,key+k)].decode();raw=b[data+d:data+d+n]
 values[name]=raw.rstrip(b'\0').decode() if fmt==0x204 else int.from_bytes(raw,'little') if fmt in [0x404,4] else raw.hex()
assert values['SAVEDATA_DIRECTORY']=='M1.GamerProfile'
for backend in results:
 param=(O/('readback-'+backend)/'mounted-param.bin').read_bytes()
 for name,off,width in [('MAINTITLE',0,128),('SUBTITLE',128,128),('DETAIL',256,1024)]:assert param[off:off+width].split(b'\0')[0].decode()==values[name]
 assert struct.unpack_from('<I',param,1280)[0]==values['SAVEDATA_LIST_PARAM']
(O/'psf-inspection.json').write_text(json.dumps(dict(version=hex(version),count=count,values=values),indent=2))
assert manifest(SRC)==original and verify_candidate()==before
(O/'commands.json').write_text(json.dumps(commands,indent=2))
result=dict(task='T1500 (carga de perfil real)',io=results,deserialization='NOT EXECUTED: provider returns raw guest buffer; no game deserializer invoked',resume_game='NOT DEMONSTRATED: no resumable world state identified in the supplied profile; no game deserialization or load-menu execution',original_unchanged=True,candidate_126_unchanged=True,candidate_manifest_sha256=before,upstream='shadPS4 f952ac205b8b31f52e47c37a15e0b22b9558f2aa PSF codec and SaveData ABI via immutable 126 provider',scope='Real console snapshot, no synthetic profile replacement, no console or full bank run')
(O/'result.json').write_text(json.dumps(result,indent=2));print('PASS T1500 real snapshot IO, exact bytes and RO metadata, POSIX + Switch host paths; no guest deserialization claim')
