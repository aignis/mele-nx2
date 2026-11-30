import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out;o.mkdir(parents=True,exist_ok=False);src=o/'source';shutil.copytree(a.base/'source',src)
 for n in ['probe_core.h','probe_config.h','probe_switch.h']:shutil.copy2(Path(__file__).with_name(n),src/n)
 p=src/'backend.cpp';s=p.read_text();anchor='  VA1354::FreezeGuard(';assert s.count(anchor)==1;s='#include "probe_config.h"\n'+s.replace(anchor,'  Probe1382::Freeze("sdmc:/switch/me1-backing-probe.cfg");\n'+anchor);p.write_text(s)
 p=src/'buffer.cpp';s=p.read_text();anchor=' VA1354::Dump("startup/T351");';assert s.count(anchor)==1
 hook='''
 if(Probe1382::requested){
  if(Guard1357::requested || Candidate115::a || Candidate115::b || T1285::enabled){std::fprintf(stderr,"T1383 guard_must_be_OFF\\n");std::exit(EXIT_FAILURE);}
  char path[1024];
  if(!lift_session_path(path,sizeof path,"candidate1383-backing.log"))std::exit(EXIT_FAILURE);
  Probe1382::Execute(static_cast<VkPhysicalDevice>(inst.GetPhysicalDevice()),static_cast<VkDevice>(inst.GetDevice()),T351::imported.size,path);
 }
'''
 s=s.replace(anchor,anchor+hook);pos=s.find('namespace VideoCore');s=s.replace('#include "commands116.h"', '#include "commands116.h"\n#include "probe_switch.h"');p.write_text(s)
 r=json.loads((a.base/'native-receipt.json').read_text());lib=o/'libshadps4_videocore_sw2.a';shutil.copy2(a.base/lib.name,lib);changed=[]
 for row in r['objects']:
  c=row['command'].copy();name=Path(c[c.index('-c')+1]).name
  if name not in ['backend.cpp','buffer.cpp']:continue
  c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(src/name);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
  with (o/(row['member']+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
  assert '.gnu.lto_' not in subprocess.check_output([P+'readelf','-SW',str(o/row['member'])],text=True)
  row.update(command=c,object_sha256=sha(o/row['member']),source_sha256=sha(src/name));changed.append(row)
 subprocess.run([P+'ar','rD',str(lib),*[str(o/x['member']) for x in changed]],check=True);subprocess.run([P+'ranlib','-D',str(lib)],check=True)
 for mode in ['off','on']:
  d=o/'configs'/mode;d.mkdir(parents=True)
  for n in ['me1-sparse-guard.cfg','me1-115-a.cfg','me1-115-b.cfg','me1-imported-snapshot.cfg','me1-backing-probe.cfg']:(d/n).write_bytes(b'1\n' if mode=='on' and n=='me1-backing-probe.cfg' else b'0\n')
 driver=a.base.parent/'driver'
 assert sha(driver/'lib/libouncevk.a')=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
 r.update(archive=lib.name,driver_files={str(p):sha(p) for p in sorted(driver.rglob('*')) if p.is_file()},task='T1385 (sonda de backing)',base_archive_sha256=sha(a.base/lib.name),archive_sha256=sha(lib),objects=changed,snapshot='NOT_USED; system return unproven',reference='119 fixed driver; retain original t1373 driver')
 for name in ['native-receipt.json','compose-recipe.json']:(o/name).write_text(json.dumps(r,indent=2))
 (o/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(o))+'\n' for p in sorted(o.rglob('*')) if p.is_file()))
 print('PASS',sha(lib),flush=True)
if __name__=='__main__':main()
