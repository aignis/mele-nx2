from pathlib import Path
import subprocess,re,json,hashlib
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';O=Path('/mnt/v/masseffect/me1-sw2/out/t3567');B=Path('/tmp/me1-build/t3567');R=O.parents[1]
B.mkdir(parents=True,exist_ok=True)
(B/'mutex.o').write_bytes(subprocess.check_output([D+'ar','p','/opt/devkitpro/libounce/lib/libounce.a','mutex.o']))
def ops(p):
 s=subprocess.check_output([D+'objdump','-d','--disassemble=mutexLock',str(p)],text=True)
 vals=[int(x,16) for x in re.findall(r'^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s',s,re.M)]
 return [0x94000000 if x&0xfc000000==0x94000000 else x for x in vals],s
# Symbol body identical except relocated BL immediates.
a,sa=ops(R/'out/t3264/switch.elf');b,sb=ops(B/'mutex.o');assert a==b and len(a)>40
(O/'selected-mutex.txt').write_text(sa+'\nARCHIVE MEMBER\n'+sb)
p=O/'handoff.json';j=json.loads(p.read_text());j['selected_mutex_instructions_equal_except_bl_relocations']=len(a);j['selected_nro_context']='T3264; cf3c75c3 E2 symbolication, original selected libounce mutex.o, not upstream replacement';p.write_text(json.dumps(j,indent=2));print('PASS selected mutex matches current archive:',len(a),'instructions')
