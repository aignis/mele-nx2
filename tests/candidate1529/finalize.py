from pathlib import Path
import json,hashlib,subprocess,shutil,tempfile
P=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity-gating-fixed');O=P.parent/'128-texture-identity';W=Path(__file__).resolve().parent
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for p in W.iterdir():
 if p.is_file() and p.suffix in ['.py','.h','.cpp'] and p.resolve()!=(P/p.name).resolve():shutil.copy2(p,P/p.name)
assert (P/'source/texture_identity1520.h').read_bytes()==(P/'texture_identity1520.h').read_bytes()
assert json.loads((P/'gating-tests.json').read_text())['status']=='PASS'
# Existing directed coverage with only the cached-state fixture replaced by real atomic getter.
s=(O/'check.cpp').read_text().replace('capture=false','test_status(0)').replace('capture=true','test_status(2)')
s=s.replace('using namespace Texture1520;','extern "C" void test_status(unsigned);\nextern "C" const char* test_raw_status(void);\nextern "C" const char* pf_switch_status(void){return test_raw_status();}\nusing namespace Texture1520;')
(P/'retained-check.cpp').write_text(s)
subprocess.run(['gcc','-std=c11','-fsanitize=address,undefined','-c',str(P/'runtime-status.c'),'-o','/tmp/t1529-status.o'],check=True)
subprocess.run(['g++','-std=c++20','-pthread','-fsanitize=address,undefined','-g',str(P/'retained-check.cpp'),'/tmp/t1529-status.o','-I'+str(P/'source'),'-o','/tmp/t1529-retained-check'],check=True)
r=subprocess.run(['/tmp/t1529-retained-check'],check=True,capture_output=True,text=True);(P/'retained-tests.log').write_text(r.stdout)
old_binding=json.loads((O/'composition-binding.json').read_text());archive=P/'libshadps4_videocore_sw2.a'
with tempfile.TemporaryDirectory(prefix='t1529-old-') as a,tempfile.TemporaryDirectory(prefix='t1529-new-') as b:
 a=Path(a);b=Path(b);subprocess.run([AR,'x',str(O/archive.name)],cwd=a,check=True);subprocess.run([AR,'x',str(archive)],cwd=b,check=True)
 assert {x.name for x in a.iterdir()}=={x.name for x in b.iterdir()}
 changed=[x.name for x in a.iterdir() if sha(x)!=sha(b/x.name)];total=len(list(a.iterdir()))
 assert set(changed)=={'backend.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o'}
 members={x.name:sha(x) for x in b.iterdir()}
for n in changed:
 out=P/(n+'.isa.json');subprocess.run(['python3',str(O.parent/'128-normandy-profile-runtime/isa-audit.py'),str(P/n),str(out)],check=True)
 j=json.loads(out.read_text());assert not j['prohibited'] and not j['observed_sme_sve']
# The API is supplied by the unchanged profiler; show the exact undefined dependency.
symbols=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(P/'src__video_core__texture_cache__texture_cache.cpp.o')],text=True)
assert 'pf_switch_status' in symbols
(P/'api-contract.txt').write_text('Existing runtime 06a3fc77: extern C const char* pf_switch_status(void). Atomic C11 load of visible, immutable literal return, no locks/IO/guest TLS; callable from concurrent texture producers. Weak missing/null getter denies admission. No new runtime objects required.\n'+ '\n'.join(l for l in symbols.splitlines() if 'pf_switch_status' in l)+'\n')
original=json.loads((P/'original-manifest.json').read_text())
for n,h in original.items():assert sha(O/n)==h,n
(P/'verification.json').write_text(json.dumps({'status':'PASS','baseline':'original defect reproduced','gating':'80000 post-DONE and 40000 concurrent RUN attempts; close in-flight; exact original C getter','retained_tests':r.stdout.strip(),'changed_members_vs_original128':changed,'unchanged_members':total-len(changed),'ISA':'PASS two objects','original_package':f'{len(original)} hashes intact','runtime':'unchanged 06a3fc77','physical_console':'not tested'},indent=2))
binding=old_binding;binding['replacements'][0]['sha256']=sha(archive)
(P/'composition-binding.json').write_text(json.dumps(binding,indent=2))
(P/'receipt.json').write_text(json.dumps({'task':'T1529 (gating sin presentacion)','archive_sha256':sha(archive),'members':members,'runtime_commit':binding['runtime_commit'],'base_nro_sha256':binding['reference_nro_sha256'],'source':{x.name:sha(x) for x in (P/'source').iterdir()},'verification':'PASS','default':'OFF'},indent=2))
manifest=[f'{sha(x)}  {x.relative_to(P)}' for x in sorted(P.rglob('*')) if x.is_file() and x.name!='SHA256SUMS' and '__pycache__' not in str(x)]
(P/'SHA256SUMS').write_text('\n'.join(manifest)+'\n')
print('PASS gating package',len(manifest),'files;',len(changed),'changed members;',len(original),'original hashes preserved')
