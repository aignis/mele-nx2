from pathlib import Path
import json,hashlib,subprocess,shutil,difflib
P=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity-gating-fixed');S=P/'source';S.mkdir(exist_ok=True)
W=Path(__file__).resolve().parent;O=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity')
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify_original():
 rows={}
 for line in (O/'SHA256SUMS').read_text().splitlines():
  h,n=line.split('  ',1);assert sha(O/n)==h,n;rows[n]=h
 return rows
original=verify_original();(P/'original-manifest.json').write_text(json.dumps(original,indent=2))
for n in ['backend.cpp','texture_cache.cpp']:shutil.copy2(O/'source'/n,S/n)
shutil.copy2(W/'texture_identity1520.h',S)
p=S/'texture_cache.cpp';s=p.read_text();assert s.count('Texture1520::enabled.load(std::memory_order_relaxed) && Texture1520::capture.load(std::memory_order_relaxed)')==3
s=s.replace('Texture1520::enabled.load(std::memory_order_relaxed) && Texture1520::capture.load(std::memory_order_relaxed)','Texture1520::Admitting()');p.write_text(s)
p=S/'backend.cpp';s=p.read_text();s=s.replace('extern "C" const char* pf_switch_status(void) __attribute__((weak));\n','');needle='Texture1520::capture.store(pf_switch_status && !std::strcmp(pf_switch_status(),"RUN"));\n    ';assert s.count(needle)==1;s=s.replace(needle,'');p.write_text(s)
full='';fix=''
for n in ['backend.cpp','texture_cache.cpp','texture_identity1520.h']:
 new=(S/n).read_text().splitlines(True);old=(O/'source'/n).read_text().splitlines(True)
 fix+=''.join(difflib.unified_diff(old,new,fromfile='a/source/'+n,tofile='b/source/'+n))
 base=(Path('/home/icasula/e2-t1404-merged/source')/n).read_text().splitlines(True) if n!='texture_identity1520.h' else []
 full+=''.join(difflib.unified_diff(base,new,fromfile='a/source/'+n if base else '/dev/null',tofile='b/source/'+n))
(P/'fix.patch').write_text(fix);(P/'delta.patch').write_text(full)
commands=[]
for o in json.loads((O/'compile-commands.json').read_text()):
 cmd=[x.replace(str(O/'source'),str(S)) for x in o['command']]
 for option,suffix in [('-o',''),('-MF','.d')]:cmd[cmd.index(option)+1]=str(P/(o['member']+suffix))
 commands.append({'member':o['member'],'command':cmd})
(P/'compile-commands.json').write_text(json.dumps(commands,indent=2))
for o in commands:
 with (P/(o['member']+'.log')).open('w') as log:r=subprocess.run(o['command'],stdout=log,stderr=subprocess.STDOUT)
 print(o['member'],r.returncode,flush=True);assert r.returncode==0
archive=P/'libshadps4_videocore_sw2.a';shutil.copy2(O/archive.name,archive)
subprocess.run([AR,'r',str(archive)]+[str(P/o['member']) for o in commands],check=True)
assert verify_original()==original
print('PASS objects/archive; original 29-file manifest intact',flush=True)
