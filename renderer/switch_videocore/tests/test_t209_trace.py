#!/usr/bin/env python3
# Actual session + diagnostics in separate TUs: verify the new required/optional
# fields share the same TLS context and persist on a controlled abort.
import argparse,json,re,resource,signal,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[3];d=r/'renderer/switch_videocore/diagnostics';u=Path('/home/icasula/e3-t5-f952-20261123/upstream');src=r/'runtime/switch/source'
(a.output/'driver.cpp').write_text('''#include "t209_growth.h"
#include "t196_buffer_diag.h"
#include "lift_session.h"
#include <cassert>
#include <cstdlib>
int main(int argc,char**argv){assert(argc==2);assert(lift_session_reserve(argv[1],"00000000000000000000000000000209",1,2));t196_init();
T209::required={4194304,5242880};T209::policy={3221225472ULL,2147483648ULL,false};
t196_range(4194304,1048576,4194304,5242880,4194304,6291456,4194304,6291456,2,1048576,1,9,8);
t196_vma_begin(2097152);t196_vma_end(-2);abort();}
''')
subprocess.run(['cc','-std=c11','-O2','-c',str(src/'lift_session.c'),'-o',str(a.output/'session.o')],check=True)
subprocess.run(['c++','-std=c++20','-O2','-I'+str(d),'-I'+str(src),'-I'+str(u/'externals/vma/include'),'-I'+str(u/'externals/vulkan-headers/include'),str(a.output/'driver.cpp'),str(d/'t196_buffer_diag.cpp'),str(a.output/'session.o'),'-o',str(a.output/'driver')],check=True)
resource.setrlimit(resource.RLIMIT_CORE,(0,0));directory=a.output/'session';directory.mkdir();proc=subprocess.run([str(a.output/'driver'),str(directory)]);assert proc.returncode==-signal.SIGABRT
log=next(directory.rglob('t8-buffer.log'));rows=[dict(re.findall(r'(\w+)=([^ ]+)',line)) for line in log.read_text().splitlines()];row=next(x for x in rows if x['event']=='range')
for key,value in dict(required_begin=4194304,required_end=5242880,anticipation_bytes=1048576,growth_allowed=0,pressure_bytes=3221225472,pressure_threshold=2147483648).items():assert int(row[key])==value
assert rows[-1]['event']=='vma_failure';(a.output/'results.json').write_text(json.dumps({'status':'PASS','scope':'cross-TU real session diagnostics; controlled abort','log':str(log)},indent=2));print('PASS cross-TU required/anticipatory/pressure fields survive abort')
