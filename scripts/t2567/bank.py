"""Actual submit API/CP bank plus aggregate telemetry, run directly in ARM QEMU."""
from pathlib import Path
import sys,json,subprocess,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2567/bank');O.mkdir(exist_ok=True);R=Path('/tmp/me1-build/t2567/source');B=Path('/tmp/me1-build/t2567-bank');B.mkdir(exist_ok=True)
sys.argv=['bank',str(R)];s=(W/'scripts/t2538/bank.py').read_text().split('rows=[]')[0].replace('out/t2538/bank','out/t2567/bank').replace('/tmp/me1-build/t2538-bank','/tmp/me1-build/t2567-bank');ns={};exec(compile(s,str(W/'scripts/t2538/bank.py'),'exec'),ns);cpp=ns['cpp']
cpp='#include "t2567_submit_measure.h"\n#include <string>\n'+cpp
cpp=cpp.replace('void reset(){','void reset(){T2567::api={};T2567::cp={};')
cpp=cpp.replace('gate=true;drain();assert((consumed==std::vector<u32>{11,22}))','assert(T2567::api.total==2 && T2567::api.live_wait==0);gate=true;drain();assert((consumed==std::vector<u32>{11,22}))')
cpp=cpp.replace('gate=true;assert(pending.get()==0);drain();','gate=true;assert(pending.get()==0);assert(T2567::api.total==1 && T2567::api.live_wait==1);drain();')
cpp=cpp.replace('assert(send(root)==-EIO);assert(T2538::registry.edges.empty());context.reset();','assert(send(root)==-EIO);assert(T2567::api.total==0 && T2567::api.live_wait==0);assert(T2538::registry.edges.empty());context.reset();')
cpp=cpp.replace(' assert(probes==0);',r'''
 assert(probes==0);
 T2567::Reporter r;std::string log;unsigned emitted=0;
 auto sink=[&](const char*p,size_t n){log.assign(p,n);++emitted;return true;};
 assert(r.Publish(1,{10,6,3},sink));assert(log.find("status=baseline")!=std::string::npos);
 assert(!r.Publish(5000000001ull,{20,9,10},sink));assert(emitted==1);
 assert(r.Publish(10000000001ull,{30,16,20},sink));
 assert(log.find("total=20 live_wait=10 live_percent_x100=5000 flips=17")!=std::string::npos);
 assert(!r.Publish(20000000001ull,{40,20,30},[](const char*,size_t){return false;}));
 assert(r.Publish(30000000001ull,{50,26,40},sink));
 assert(log.find("elapsed_ns=20000000000 total=20 live_wait=10")!=std::string::npos && log.find("enqueue_failures=1")!=std::string::npos);
 assert(r.Publish(40000000001ull,{50,26,41},sink));assert(log.find("total=0 live_wait=0 live_percent_x100=0")!=std::string::npos);
 puts("PASS T2567 actual API counters: 2 owned/no wait; 1 live/wait; failed capture excluded; reporter baseline, 50%, zero denominator, throttle and sink failure cumulative recovery");
''')
# Exercise the exact production Publish expression on CP through the real SPSC sink.
queue=R/'runtime/switch/source/lift_t633_queue.h';queue.parent.mkdir(parents=True,exist_ok=True)
queue.write_bytes(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','56894c2f:runtime/switch/source/lift_t633_queue.h']))
cpp='#include "'+str(queue)+'"\n'+cpp
backend=(R/'renderer/base133/layers/01/backend.cpp').read_text();hook=next(x.strip()for x in backend.splitlines()if 'T2567::cp.Publish('in x)
cpp=cpp.replace('  ++presented;', '  '+hook+'\n  ++presented;')
cpp=cpp.replace('context.reset();assert(T2538::registry.edges.empty());\n puts("PASS blocked CP', 'assert(lift_vc_present(0,0)==0);context->work->Run([]{});std::string actual; /* sink checks below use cumulative output */ context.reset();assert(T2538::registry.edges.empty());\n puts("PASS blocked CP')
cpp=cpp.replace('T2567::Reporter r;', 'assert(t633_queue.accepted>0);assert(std::string(t633_queue.data[0],t633_queue.sizes[0]).find("cumulative_total=2 cumulative_live_wait=0 cumulative_flips=1")!=std::string::npos);T2567::Reporter r;')
assert hook in cpp
(O/'bank.cpp').write_text(cpp)
# Existing cross-QEMU recipe, now compiling this newly generated bank and header.
s=(W/'scripts/t2538/qemu.py').read_text().replace('out/t2538','out/t2567').replace('/tmp/me1-build/t2538-bank','/tmp/me1-build/t2567-bank').replace("'t2538_indirect_owner.h',","'t2567_submit_measure.h','t2538_indirect_owner.h',")
exec(compile(s,str(W/'scripts/t2538/qemu.py'),'exec'),{'__file__':str(W/'scripts/t2538/qemu.py')})
