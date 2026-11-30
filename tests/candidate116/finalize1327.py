"""T1327 (caja negra ligera): finalize116 from verified native1320, no NRO."""
import argparse,json,shutil,subprocess,hashlib,re
from pathlib import Path
from build import PREFIX,sha
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
 receipt=json.loads((a.base/'native-receipt.json').read_text());assert sha(a.base/'libshadps4_videocore_sw2.a')==receipt['archive_sha256']
 shutil.copytree(a.base/'source',o/'source')
 for r in receipt['objects']:
  assert sha(a.base/r['member'])==r['object_sha256'];shutil.copyfile(a.base/r['member'],o/r['member'])
 row=next(r for r in receipt['objects'] if r['member'].endswith('__buffer.cpp.o'))
 dep=(a.base/(row['member']+'.d')).read_text();paths=re.findall(r'\S*t8_oom_diag.cpp',dep);assert len(paths)==1
 base=Path(paths[0]);original=base.read_text();s=original
 old='if(active){++bink_active;';new='if(active){Blackbox116::Create(4,uint64_t(h)+1);++bink_active;';assert old in s;s=s.replace(old,new)
 old='else {--bink_active;';new='else {Blackbox116::Life(6,4,uint64_t(h)+1);--bink_active;';assert old in s;s=s.replace(old,new)
 (o/'source/t8_oom_diag.cpp').write_text(s);shutil.copyfile(base,o/'base-t8_oom_diag.cpp')
 c=row['command'].copy();c.insert(1,'-I'+str(o/'source'));c[c.index('-c')+1]=str(o/'source/buffer.cpp');c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
 with (o/'buffer.log').open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
 assert str(o/'source/t8_oom_diag.cpp') in (o/(row['member']+'.d')).read_text()
 assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(o/row['member'])],text=True)
 row.update(command=c,object_sha256=sha(o/row['member']))
 lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(a.base/lib.name,lib)
 subprocess.run([PREFIX+'ar','rD',str(lib),str(o/row['member'])],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
 receipt.update(task='T1327 (caja negra ligera)',archive_sha256=sha(lib),file_close_hook=dict(source=str(base),source_sha256=sha(base),patched_sha256=sha(o/'source/t8_oom_diag.cpp'),member=row['member'],meaning='FIOS Bink file close, not decoder close',action=6,kind=4,handle='FIOS handle + 1',generation='per observed inactive-to-active transition',dump=False))
 (o/'native-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 # Test the actual extracted hook: real transition only, generation on reopen,
 # event publication with no I/O and no exceptional dump.
 begin=s.index('static bool bink_handles[');end=s.index('extern "C" int t537_bink_active',begin)
 fixture='#include "blackbox116.h"\n#include <mutex>\n#include <cassert>\nnamespace T63 {unsigned opens{},closes{};}\nstd::mutex t33_mutex;\n'+s[begin:end]+r'''
int main(){using namespace Blackbox116;auto n=events.next.load();
t537_bink_handle(8,1);auto first=Lookup(4,9).generation;
t537_bink_handle(8,0);assert(events.next==n+2);Event e;events.Read((n+1)%512,e);
assert(e.action==6 && e.resource.handle==9 && e.resource.generation==first);
t537_bink_handle(8,0);assert(events.next==n+2);
t537_bink_handle(8,1);assert(Lookup(4,9).generation>first);t537_bink_handle(8,0);
assert(Journal115::records==0 && Journal115::io_errors==0 && fd==-1);
std::puts("PASS actual file-close hook: event only, no dump or I/O, duplicate close ignored, reopen generation advances");}
'''
 (o/'hook-check.cpp').write_text(fixture)
 subprocess.run(['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-pthread','-I'+str(o/'source'),str(o/'hook-check.cpp'),'-o',str(o/'hook-check')],check=True)
 done=subprocess.run([str(o/'hook-check')],check=True,capture_output=True,text=True);(o/'hook-check.log').write_text(done.stdout+done.stderr)
 print(done.stdout.strip());print('PASS native116 final archive',sha(lib),flush=True)
if __name__=='__main__':main()
