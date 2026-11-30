"""Periodic tail persistence and abrupt failure test; no GPU event fsyncs."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import time
import re

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(Path(__file__).with_name('journal115.h'),o/'journal115.h')
    (o/'main.cpp').write_text(r'''
#include "journal115.h"
#include <string>
int main(int argc,char** argv){
 std::string root=argv[1];Journal115::Start((root+"/periodic.log").c_str(),(root+"/final.log").c_str());
 for(uint64_t n=1;n<=35;++n){std::array<uint64_t,16> data{};data.fill(n);Journal115::Publish(data);std::this_thread::sleep_for(std::chrono::milliseconds(100));}
 // A stalled GPU recording thread no longer updates the snapshot; the journal
 // must still emit its sequence/age throughout the final interval.
 std::this_thread::sleep_for(std::chrono::seconds(2));
 if(argc>2){Journal115::Fatal();std::_Exit(9);}
 for(;;)std::this_thread::sleep_for(std::chrono::milliseconds(100));
}
''')
    subprocess.run(['g++','-std=c++23','-O1','-pthread',str(o/'main.cpp'),'-o',str(o/'journal')],check=True)
    results=[]
    for name,fatal in [('device-failure',True),('abrupt-kill',False)]:
        folder=o/name;folder.mkdir()
        p=subprocess.Popen([str(o/'journal'),str(folder)]+(['fatal'] if fatal else []))
        if fatal:assert p.wait(timeout=10)==9
        else:time.sleep(5.7);p.kill();p.wait(timeout=2)
        lines=(folder/'periodic.log').read_text().splitlines()
        parsed=[dict((k,int(v)) for k,v in re.findall(r'(record|ms|seq|published_ms|coherent|io_errors)=(\d+)',line)) for line in lines]
        assert len(parsed)>=6 and all(p['coherent']==1 and p['io_errors']==0 for p in parsed)
        assert all(b['ms']-a['ms']<1400 for a,b in zip(parsed,parsed[1:]))
        assert parsed[-1]['seq']==70 and parsed[-1]['ms']-parsed[-1]['published_ms']>=1400
        if fatal:assert 'kind=failure' in (folder/'final.log').read_text() and 'seq=70 ' in (folder/'final.log').read_text()
        results.append(dict(mode=name,records=len(parsed),last_sequence=parsed[-1]['seq'],final_snapshot_age_ms=parsed[-1]['ms']-parsed[-1]['published_ms'],status='PASS'))
    (o/'receipt.json').write_text(json.dumps(dict(results=results,run111_gap_seconds=56.655,
        gap_reason='T1285 aggregates are emitted per 1024 submits, not on a wall-clock schedule. This is an unsampled tail, not evidence of write loss.',
        source_evidence='t1312-run111/analysis.json aggregates; last 12:12:51.255, failure 12:13:47.910',
        durability='unbuffered write records; fsync once per periodic checkpoint and once on fatal; no fsync on normal GPU events',
        limitations=['host filesystem tested; Horizon SD persistence not physically validated','hard power loss may lose data after the last successful periodic fsync','sequence and published_ms explicitly expose an unchanged/stalled snapshot']),indent=2)+'\n')
    print('PASS periodic final interval, stale snapshot visible, fatal and SIGKILL preservation')

if __name__=='__main__':main()
