from pathlib import Path
import subprocess,shutil,json,hashlib,importlib.util
P=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity')
W=Path(__file__).resolve().parent
for n in ['build.py','texture_identity1520.h','check.cpp','decode.py','finalize.py']:
 if (W/n).resolve()!=(P/n).resolve():shutil.copy2(W/n,P/n)
assert (P/'source/texture_identity1520.h').read_bytes()==(P/'texture_identity1520.h').read_bytes(), 'header changed after build'
cmd=['g++','-std=c++20','-Wall','-Wextra','-Werror','-pthread','-fsanitize=address,undefined','-g',str(P/'check.cpp'),'-o','/tmp/t1520-check']
subprocess.run(cmd,check=True)
r=subprocess.run(['/tmp/t1520-check'],check=True,capture_output=True,text=True);(P/'tests.log').write_text(r.stdout)
spec=importlib.util.spec_from_file_location('decode1520',P/'decode.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
header,events,status=m.decode('/tmp/t1520-on.bin');assert len(events)==16384 and 'file_lost=1024' in status
assert all(e['kind']==1 for e in events)
assert m.equivalent(dict(events[0],hash_valid=0),dict(events[1],hash_valid=0))=='indeterminate'
assert m.equivalent(dict(events[0],hash_valid=1),dict(events[1],hash_valid=1))=='equivalent'
assert m.equivalent(dict(events[0],hash_valid=1),dict(events[1],hash_valid=1,hash=999))=='different'
(P/'decoder-test.json').write_text(json.dumps({'status':'PASS','events':len(events),'event_size':m.FORMAT.size,'footer':status.strip()},indent=2))
# Compile the literal capture helper with a minimal value-only image fixture.
src=(P/'source/texture_cache.cpp').read_text();a=src.index('static Texture1520::Event Identity1520');b=src.index('static constexpr u64 PageShift',a)
helper=src[a:b]
fixture=r'''#include "texture_identity1520.h"
#include <cassert>
namespace T8::Profile {uint64_t Now(){return 123;}}
struct Image {uint64_t image_uid=41,hash=99;struct Info {
 uint64_t guest_address=4096,guest_size=64;struct {unsigned width=4,height=4,depth=1;}size;
 unsigned pixel_format=2,type=3;struct {unsigned levels=1,layers=1;}resources;
 unsigned num_samples=1,pitch=4,tile_mode=0,num_bits=32,array_mode=0,bank_swizzle=0;bool alt_tile=false;
}info;};
'''
fixture+=helper+r'''
int main(){Texture1520::Event e;{Image image;e=Identity1520(image,Texture1520::Upload,Texture1520::CpuUpload,64,7);image.image_uid=99;image.hash=2;image.info.guest_address=0;}
 assert(e.uid==41 && e.hash==99 && e.hash_valid==0 && e.address==4096 && e.size==64 && e.bytes==64 && e.tick==7 && e.time_ns==123 && e.width==4 && e.levels==1);}
'''
(P/'hook-check.cpp').write_text(fixture)
subprocess.run(['g++','-std=c++20','-pthread','-fsanitize=address,undefined',str(P/'hook-check.cpp'),'-I'+str(P/'source'),'-o','/tmp/t1520-hook-check'],check=True)
subprocess.run(['/tmp/t1520-hook-check'],check=True)
assert src.count('Texture1520::Push(Identity1520(')==3
assert (P/'source/backend.cpp').read_text().count('Texture1520::Presented(')==1

AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
A=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a')
B=P/A.name
base=Path('/tmp/t1520-base-members');new=Path('/tmp/t1520-new-members');base.mkdir(exist_ok=True);new.mkdir(exist_ok=True)
subprocess.run([AR,'x',str(A)],cwd=base,check=True);subprocess.run([AR,'x',str(B)],cwd=new,check=True)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert {p.name for p in base.iterdir()}=={p.name for p in new.iterdir()}
changed=[p.name for p in base.iterdir() if h(p)!=h(new/p.name)]
assert set(changed)=={'backend.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o'}
isa=[]
for n in changed:
 out=P/(n+'.isa.json');subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-runtime/isa-audit.py',str(P/n),str(out)],check=True)
 j=json.loads(out.read_text());assert not j['prohibited'] and not j['observed_sme_sve'];isa.append(j)
(P/'verification.json').write_text(json.dumps({'status':'PASS','tests':r.stdout.strip(),'decoder':'PASS','changed_members':changed,'unchanged_members':len(list(base.iterdir()))-len(changed),'isa':'PASS','physical_console':'not tested','hash_policy':'all legacy hook hashes unqualified; identity indeterminate','reference_source':'unmodified source recompiles byte-identically to effective 126 members'},indent=2))
# Binding is published last, after all checks; consumer E2 reads the exact contract.
ref='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
binding={'ready':True,'reference_nro_sha256':ref,'runtime_commit':'06a3fc77c8aec6744d90c524189c5970e53bfa0d','replacements':[{'kind':'archive','reference':str(A),'reference_sha256':h(A),'path':B.name,'sha256':h(B)}],'verification':'PASS'}
(P/'composition-binding.json').write_text(json.dumps(binding,indent=2))
(P/'receipt.json').write_text(json.dumps({'task':'T1520 (identidad de texturas)','base_nro_sha256':ref,'runtime_commit':binding['runtime_commit'],'archive_sha256':h(B),'objects':{n:h(P/n) for n in changed},'source':{p.name:h(p) for p in (P/'source').iterdir() if p.is_file()},'verification':'PASS','default':'OFF','scope':'instrumentation only; legacy content identity indeterminate'},indent=2))
manifest=[]
for p in sorted(P.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in str(p):manifest.append(f'{h(p)}  {p.relative_to(P)}')
(P/'SHA256SUMS').write_text('\n'.join(manifest)+'\n')
print('PASS final package',len(manifest),'files;',len(changed),'changed archive members; binding READY')
