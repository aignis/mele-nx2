from pathlib import Path
import hashlib,subprocess,re,json,shutil
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/126-real-profile-load';C=O/'consumer';E=P/'out/125-indirect-savedata-prepared';FIX=P/'out/126-savedata-fix';image=Path('/home/icasula/e2-t29-qemu-20261124/guest_image.bin');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
# Verify frozen 126, original real snapshot and native-test copy.
for l in (FIX/'SHA256SUMS').read_text().splitlines():
 digest,name=l.split('  ',1);assert sha(FIX/name)==digest,name
original=P/'out/run125-analysis/savedata-snapshot';manifest=json.loads((original/'manifest.sha256.json').read_text())
for f in manifest['files']:
 rel=Path(f['remote']).relative_to('/me1/savedata');assert sha(original/rel)==f['sha256'];assert sha(C/'snapshot-copy'/rel)==f['sha256']
# Save exact native-input disassembly segments, without retaining full game image.
segments={'enum':(0x161f1e0,0x161fdd0),'reader':(0x161fdd0,0x1620bb0),'load-caller':(0x1c59380,0x1c59d10),'consumer-entry':(0x1c4ac50,0x1c4b200),'profile-serializer':(0x1c4c610,0x1c4d7c0),'path-builder':(0x1c5d310,0x1c5d900)}
for n,(start,end) in segments.items():
 s=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--start-address='+hex(start),'--stop-address='+hex(end),str(image)],text=True);(C/(n+'.dis')).write_text(s)
identity=json.loads((E/'identity-effective.json').read_text());targets={0x161f1e0,0x161fdd0,0x1c59380,0x1c59d10,0x1c4ac50,0x1c4c610};bindings=[];last=None
for line in (E/'125-indirect-savedata-ME1.map').read_text().splitlines():
 m=re.search(r'^ \.text\s+0x[0-9a-f]+\s+0x[0-9a-f]+\s+(/.*code_\d+\.o)',line)
 if m:last=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+_fn_0x([0-9a-f]+)$',line)
 if m and int(m[2],16) in targets:
  assert last;obj=Path(last);digest=sha(obj);assert digest==identity['corpus'][last];bindings.append(dict(guest_entry='0x'+m[2],effective_host_entry=m[1],object=last,sha256=digest))
assert len(bindings)==len(targets)
# Capture source evidence of the missing stat dispatch separately from execution.
shim=E/'candidate-inputs/sw_libc_shims.c';s=shim.read_text();i=s.index('if (str_eq(name, "sceKernelOpen") || str_eq(name, "sceKernelStat"))');excerpt=s[i:s.index('if (str_eq(name, "sceKernelRead"))',i)]
assert 'return 0x80020002ull' in excerpt
provider=FIX/'source/lift_savedata.c';s2=provider.read_text();i2=s2.index('if(!(EQ("sceKernelOpen")');end=s2.index('return 0;',i2)+9
(C/'stat-gap.txt').write_text('T1502 (consumidor UE3). No patch; candidate 126 unchanged.\n'+str(provider)+' SHA256 '+sha(provider)+'\n'+s2[i2:end]+'\n'+str(shim)+' SHA256 '+sha(shim)+'\n'+excerpt+'\nActual x86 reader: sceKernelStat at 0x16207ac, negative result skips Open at 0x16207fe -> 0x1620a01. See reader.dis.\nProvider unhandled status and unchanged buffers executed by native.c STAT_PROBE while mounted RO. Legacy ENOENT is source evidence, not a separately executed shim.\n')
res=json.loads((C/'native-result.json').read_text());assert len(res['results'])==4 and all(x['rc']==0 for x in res['results']);assert all('flag53c=3 version=50' in x['stdout'] and 'pairs_at_250=98' in x['stdout'] for x in res['results'][:2]);assert all('rejected=1' in x['stdout'] for x in res['results'][2:])
res['corpus_bindings']=bindings;res['effective_125_elf_sha256']=sha(E/'125-indirect-savedata-ME1-nx2.elf');res['profile_input_sha256']=next(f['sha256'] for f in manifest['files'] if f['remote'].endswith('/GamerProfile.ps4sav'));res['candidate_126_unchanged']=True;res['original_unchanged']=True
res['acceptance']='PASS native x86 actual 0x1c4ac50 -> 0x1c4c610, CRC and real memory archive, version 50, return 1, bit accepted, 98 pairs verified; two fresh processes'
res['limits']='Not an AArch64 translation test, full UE3-object installation, menu visibility or resumable career. Game reader chain not run end-to-end: sceKernelStat remains unhandled and inherited shim returns ENOENT by source inspection. No subsystems are missing for the isolated native profile deserializer; full game path needs stat mapping and initialized storage/file-manager objects.'
(C/'result.json').write_text(json.dumps(res,indent=2))
# Preserve the original T1500 scope while pointing readers to the later acceptance.
prior=json.loads((O/'result.json').read_text());prior['later_T1502']=dict(result='consumer/result.json',native_real_profile_acceptance='PASS',full_game_load='NOT EXECUTED; stat gap separated',resumable_career='NOT DEMONSTRATED');(O/'result.json').write_text(json.dumps(prior,indent=2))
import struct
b=image.read_bytes();vt=[]
for base in [0x23d8dc8,0x23dab98]:
 enum,reader=struct.unpack_from('<QQ',b,base+0x78);assert (enum,reader)==(0x161f1e0,0x161fdd0);vt.append(dict(base=hex(base),slot78=hex(enum),slot80=hex(reader)))
(C/'vtable-evidence.json').write_text(json.dumps(vt,indent=2))

for n in ['scan.py','native.py','native.c','finalize.py','RECIPE.txt']:
 if H/n!=C/n:shutil.copy2(H/n,C/n)
base=(O/'RECIPE.txt').read_text();marker='\nT1502 (consumidor UE3), ampliacion posterior:'
if marker in base:base=base.split(marker)[0]
(O/'RECIPE.txt').write_text(base+marker+'\nAceptacion del perfil real acreditada en native x86; vease consumer/RECIPE.txt y consumer/result.json.\nLa conclusion anterior de T1500 queda limitada a su banco de IO. No se acredita partida retomable.\nNueva brecha: sceKernelStat sin interceptar en el 126, heredado devuelve ENOENT; no se modifica candidata.\n')
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS');(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.relative_to(O).as_posix()+'\n' for p in files))
print('PASS T1502:',len(bindings),'effective corpus entries, real acceptance + negative controls, frozen 126 and originals unchanged;',len(files),'hashes')
