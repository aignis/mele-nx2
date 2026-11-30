"""T1320 (caja negra ligera): prepare OFF files; verify actual frozen runtime state.

No FTP or composition. --run requires logs from the delivered116 run, not115.
"""
import argparse,hashlib,json,re,shutil,subprocess
from pathlib import Path
from build import HERE
NAMES=['me1-115-a.cfg','me1-115-b.cfg','me1-imported-snapshot.cfg']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def runtime(run):
 evidence=(run/'candidate115.log').read_text()
 assert re.search(r'115 frozen A=0 B=0\b',evidence),'missing effective A/B OFF'
 assert re.search(r'115 copy frozen enabled=0\b',evidence),'missing effective copy OFF'
 assert not re.search(r'115 frozen A=1|115 frozen A=0 B=1|115 copy frozen enabled=1',evidence),'ON state in run'
 rows=[]
 for line in (run/'candidate115-journal.log').read_text().splitlines():
  m=re.search(r'seq=(\d+).*coherent=1 .*values=(\d+),(\d+),(\d+),',line)
  if m and int(m[1])>0:
   assert list(map(int,m.group(2,3,4)))==[0,0,0],'nonzero published GPU recording state'
   rows.append(int(m[1]))
 assert rows,'no coherent post-submit state; boot zeroes do not establish effective OFF'
 return dict(status='PASS',frozen=[0,0,0],coherent_post_submit_rows=len(rows),last_sequence=rows[-1],
  evidence_sha256=sha(run/'candidate115.log'),journal_sha256=sha(run/'candidate115-journal.log'))
def prepare(out,source):
 out.mkdir(parents=True,exist_ok=False);cfg=out/'configs';cfg.mkdir();check=out/'check';check.mkdir()
 for n in NAMES:(cfg/n).write_bytes(b'0\n')
 for n in ['candidate115.h','journal115.h','t1285_snapshot.h','blackbox116.h','capture116.h']:
  shutil.copyfile(source/n,check/n)
 code=r'''
#include <vulkan/vulkan.hpp>
#include "candidate115.h"
#include "t1285_snapshot.h"
#include "capture116.h"
#include <cassert>
int main(int argc,char** argv) {
 assert(argc==4);
 T1285::Freeze(argv[3]);Candidate115::Freeze(argv[1],argv[2]);
 assert(!Candidate115::a && !Candidate115::b && !T1285::enabled);
 // These are the actual sealed production parsers, including their freeze guards.
 for(int i=1;i<4;++i){auto* f=std::fopen(argv[i],"wb");assert(f);std::fputs("1\n",f);std::fclose(f);}
 T1285::Freeze(argv[3]);Candidate115::Freeze(argv[1],argv[2]);
 assert(!Candidate115::a && !Candidate115::b && !T1285::enabled);
 std::array<vk::WriteDescriptorSet,0> writes{};std::array<uint64_t,1> push{};
 Blackbox116::Capture(1,0,vk::Pipeline{},7,writes,push,false,1,1,1);
 assert(Blackbox116::dispatches.next.load()==1);
 std::puts("PASS A=0 B=0 copy=0 frozen after file replacement; blackbox capture active");
}
'''
 (check/'freeze.cpp').write_text(code)
 subprocess.run(['g++','-std=c++23','-O2','-pthread',str(check/'freeze.cpp'),'-o',str(check/'freeze')],check=True)
 paths=[]
 for n in NAMES:shutil.copyfile(cfg/n,check/n);paths.append(str(check/n))
 result=subprocess.run([str(check/'freeze'),*paths],check=True,capture_output=True,text=True)
 (check/'result.log').write_text(result.stdout+result.stderr)
 for n in NAMES:(check/n).write_bytes(b'0\n')
 assert all((cfg/n).read_bytes()==b'0\n' for n in NAMES)
 receipt=dict(task='T1327 (caja negra ligera)',status='PREPARED ONLY; NO FTP; USE WITH COMPLETE116 AFTER SINGLE REVIEW',
  archive_sha256=sha(source.parent/'libshadps4_videocore_sw2.a'),files={n:dict(bytes=2,sha256=sha(cfg/n),remote='/switch/'+n) for n in NAMES},
  requested=dict(A=0,B=0,copy=0,blackbox='enabled',robustness2='unchanged'),
  freeze_check='PASS production headers, overwrite to ON and refreeze stays OFF; blackbox still records',
  source_headers={n:sha(check/n) for n in ['candidate115.h','journal115.h','t1285_snapshot.h','blackbox116.h','capture116.h']},
  delivery=['Use complete116 and single review; decoder hook deferred by T1327, file-close event only.',
   'Replace ALL THREE remote /switch configuration files with configs/*.cfg. Existing115 files may remain ON until delivery.',
   'Verify remote contents are exactly bytes 30 0a; SIZE alone does not establish OFF.',
   'Restart before guest; frozen options require restart.',
   'Collect logs from that116 run and invoke recipe/activation.py --run RUN_DIRECTORY.',
   'Require frozen A=0 B=0, copy=0 and coherent post-submit CPU journal values=0,0,0. Boot zeroes alone do not pass.',
   'Verify116 identity and a nonempty blackbox journal separately; host parser checks do not establish console state.'])
 (out/'activation-off.json').write_text(json.dumps(receipt,indent=2)+'\n');shutil.copytree(HERE,out/'recipe',ignore=shutil.ignore_patterns('__pycache__'))
 print(result.stdout.strip());print('PASS prepared three OFF activators; no remote state changed')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--source',type=Path);ap.add_argument('--run',type=Path);a=ap.parse_args()
 if a.run:print(json.dumps(runtime(a.run),indent=2))
 else:assert a.out and a.source;prepare(a.out,a.source)
if __name__=='__main__':main()
