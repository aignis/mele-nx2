"""Exercise the actual production complete-range checker and report cap."""
import argparse
from pathlib import Path
import shutil
import subprocess
import json

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
    for n in ['candidate115.h','journal115.h']:shutil.copyfile(a.stage/'source'/n,o/n)
    s=(a.stage/'source/liverpool.cpp').read_text()
    body=s[s.index('namespace Candidate115 {'):s.index('namespace AmdGpu {')]
    (o/'unit.cpp').write_text('''#include "candidate115.h"
namespace Core {struct Memory {static constexpr uint64_t ManagedMinimum=100;};}
namespace T8 {struct Range{uint64_t begin,end;};inline uint64_t guest_size=1000;inline std::vector<Range> mapped;}
'''+body+'''
int main(){
 using Candidate115::CheckDestination;using Candidate115::invalid_destinations;
 T8::mapped={{100,104},{104,108}};CheckDestination("EOP",100,8);assert(invalid_destinations==0);
 T8::mapped={{100,103},{104,108}};CheckDestination("EOP",100,8);assert(invalid_destinations==1);
 T8::mapped={{100,107}};CheckDestination("EOP",100,8);assert(invalid_destinations==2);
 CheckDestination("EOP",UINT64_MAX-2,8);assert(invalid_destinations==3);
 CheckDestination("EOP",UINT64_MAX,0);assert(invalid_destinations==3);
 for(int i=0;i<40;++i)CheckDestination("EOP",100,8);
 assert(invalid_destinations==43);
 for(const char* kind:{"RELEASE_MEM","WRITE_DATA"})for(int i=0;i<40;++i)CheckDestination(kind,100,8);
 assert(invalid_destinations==123);
}
''')
    subprocess.run(['g++','-std=c++23','-O1','-fsanitize=address,undefined',str(o/'unit.cpp'),'-o',str(o/'unit')],check=True)
    with (o/'result.log').open('w') as log:subprocess.run([str(o/'unit')],stderr=log,stdout=log,check=True)
    lines=(o/'result.log').read_text().splitlines()
    assert len(lines)==96 and all(sum('kind='+k+' ' in l for l in lines)==32 for k in ['EOP','RELEASE_MEM','WRITE_DATA'])
    (o/'config.cpp').write_text('''#include "candidate115.h"
int main(int argc,char** argv){
 Candidate115::Freeze(argv[1],argv[2]);bool a=Candidate115::a,b=Candidate115::b;
 assert(a==(argv[3][0]=='1') && b==(argv[4][0]=='1'));
 Candidate115::Freeze("missing","missing");assert(Candidate115::a==a&&Candidate115::b==b);
}
''')
    subprocess.run(['g++','-std=c++23','-O1',str(o/'config.cpp'),'-o',str(o/'config')],check=True)
    for n in ['0','1']:(o/(n+'.cfg')).write_text(n+'\n')
    with (o/'config.log').open('w') as log:
        for aa in ['0','1']:
            for bb in ['0','1']:subprocess.run([str(o/'config'),str(o/(aa+'.cfg')),str(o/(bb+'.cfg')),aa,bb],stdout=log,stderr=log,check=True)
        subprocess.run([str(o/'config'),str(o/'missing'),str(o/'missing'),'0','0'],stdout=log,stderr=log,check=True)
    (o/'receipt.json').write_text(json.dumps(dict(status='PASS',destinations='complete range, adjacent mappings, interior hole, missing last byte, overflow, no-write; unchanged access policy',
        report_bound='first 32 per opcode, total retained; 123 invalid, 96 detail lines',configuration='four independent A/B combinations, missing OFF, frozen on repeat'),indent=2)+'\n')
    print('PASS full production destination ranges, bounded reports, independent/frozen A/B')

if __name__=='__main__':main()
