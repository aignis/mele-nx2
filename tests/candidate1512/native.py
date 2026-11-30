from pathlib import Path
import subprocess,json,re,hashlib,shutil,resource
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/126-savedata-stat/consumer';O.mkdir(exist_ok=True);S=P/'out/126-savedata-stat/source'
image=Path('/home/icasula/e2-t29-qemu-20261124/guest_image.bin');assert hashlib.sha256(image.read_bytes()).hexdigest()=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
mapfile=Path('/home/icasula/e2-integration-me1/out/t543-qemu/bench/artifacts/out/codex-imports/final/import_map.c');text=mapfile.read_text();rows=[]
for m in re.finditer(r'\{UINT64_C\(0x[0-9a-f]+\), UINT64_C\(0x([0-9a-f]+)\), \d+, \d+, "[^"]*", "[^"]*", ("[^"]*"|0), ',text):
 slot=int(m[1],16);name=json.loads(m[2]) if m[2]!='0' else 'UNRESOLVED';rows.append((slot,name))
assert 500<len(rows)<1500
(O/'imports.inc').write_text('static const struct Import imports[]={\n'+''.join('{0x%x,%s},\n'%(slot,json.dumps(name)) for slot,name in rows)+'};\n')
for n in ['native.c','native.py']:
 dest=O/n
 if H/n!=dest:shutil.copy2(H/n,dest)
commands=[];log=[]
def run(c):
 commands.append(c);r=subprocess.run(c,capture_output=True,text=True);log.append(str(c)+'\n'+r.stdout+r.stderr);assert not r.returncode,r.stderr
for name in ['lift_savedata.c','lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
 cpp=name.endswith('.cpp');run(['g++' if cpp else 'gcc','-std=c++23' if cpp else '-std=gnu11','-O1','-g','-pthread','-I'+str(S/'psf_upstream'),'-c',str(S/name),'-o',str(O/(Path(name).stem+'.o'))])
run(['gcc','-std=gnu11','-O1','-g','-fPIE','-I'+str(S),'-I'+str(O),'-c',str(H/'native.c'),'-o',str(O/'native.o')])
run(['g++','-pie','-pthread',str(O/'native.o'),str(O/'lift_savedata.o'),str(O/'lift_savedata_psf.o'),str(O/'psf.o'),'-ldl','-o',str(O/'native-consumer')])
root=O/'snapshot-copy';shutil.copytree(P/'out/126-real-profile-load/input-copy',root,dirs_exist_ok=True)
results=[]
for mode in ['real','real','corrupt','truncated','absent']:
 profile=root/'268435457/M1.GamerProfile/GamerProfile.ps4sav';original=(P/'out/126-real-profile-load/input-copy/268435457/M1.GamerProfile/GamerProfile.ps4sav').read_bytes()
 profile.write_bytes(original[:11] if mode=='truncated' else original)
 if mode=='corrupt':
  x=bytearray(original);x[17]^=0x40;profile.write_bytes(x)
 if mode=='absent':profile.unlink()
 c=[str(O/'native-consumer'),str(image),str(root),mode];r=subprocess.run(c,capture_output=True,text=True,timeout=55,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)));log.append('NATIVE RUN '+str(c)+'\n'+r.stdout+r.stderr);results.append(dict(mode=mode,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));commands.append(c)
(O/'native.log').write_text('\n'.join(log));(O/'native-command.json').write_text(json.dumps(commands,indent=2));(O/'native-result.json').write_text(json.dumps(dict(results=results,image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),import_map=str(mapfile),import_map_sha256=hashlib.sha256(mapfile.read_bytes()).hexdigest(),imports=len(rows),code_unmodified=True,scope='native x86 guest-image execution, standard libc import bindings including UTF16 wcslen, stack guard, kernel IO bridge; reader suffix with supplied context; code pages RX; real profile from immutable provider read; flag bit 2 per actual caller'),indent=2));print('NATIVE RESULTS',[(r['mode'],r['rc'],r['stdout'].strip(),r['stderr'].strip()) for r in results]);assert all(r['rc']==0 for r in results)
