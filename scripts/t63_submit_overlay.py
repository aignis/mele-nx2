#!/usr/bin/env python3
"""Apply after base62 EOS overlay; count resumed DCB starts/completions, no waits."""
def transform(text):
 switch,other=text.split('\n#else\n',1)
 assert 'T63::dcb_begin' not in switch
 switch='#include "t63_submit_gate.h"\n'+switch
 a=switch.index('Liverpool::ProcessGraphics(')
 b=switch.index('    FIBER_ENTER(dcb_task_name);',a)
 switch=switch[:b]+switch[b:].replace('    FIBER_ENTER(dcb_task_name);','    FIBER_ENTER(dcb_task_name);\n    ++T63::dcb_begin; ++T63::dcb_live;',1)
 b=switch.index('    FIBER_EXIT;',b)
 switch=switch[:b]+'    ++T63::dcb_end; --T63::dcb_live;\n'+switch[b:]
 return switch+'\n#else\n'+other
