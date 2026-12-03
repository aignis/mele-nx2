"""Compose ONLY a build copy of runtime_lift.c; never edit shared/runtime sources.
E2 adds lift_autobench{,_switch}.c to the link. No NRO creation here.
"""
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
assert a.source.resolve()!=a.output.resolve()
s=a.source.read_text();hooks=[('#include "lift_exit_chord.h"','#include "lift_exit_chord.h"\n#include "lift_autobench.h"'),('    while (appletMainLoop()) {','    lift_autobench_init(armTicksToNs(armGetSystemTick()));\n    while (appletMainLoop()) {'),('        uint64_t hid = padGetButtons(&pad);','        uint64_t hid = padGetButtons(&pad);\n        if (lift_autobench_poll(armTicksToNs(armGetSystemTick()), &hid)) break;'),('            HidAnalogStickState l = padGetStickPos(&pad, 0), r = padGetStickPos(&pad, 1);','            HidAnalogStickState l = padGetStickPos(&pad, 0), r = padGetStickPos(&pad, 1);\n            if(lift_autobench_active()) l.x=l.y=r.x=r.y=0;')]
for old,new in hooks:
 assert s.count(old)==1,old
 s=s.replace(old,new)
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(s)
