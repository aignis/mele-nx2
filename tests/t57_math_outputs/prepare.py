from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tests/t51_fios_publication'))
import importlib.util
_spec=importlib.util.spec_from_file_location("t51_prepare",root/"tests/t51_fios_publication/prepare.py");_mod=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_mod)
generate_libc=_mod.generate
# Import this module by filename in runners to avoid the same-name module cache.
def fast_source(raw):
 return raw.replace('__asm__ volatile("mrs %0, cntvct_el0" : "=r"(value));','value=0; /* unused timer, host bank only */')

def math_source(raw):
 return raw.replace('extern uint8_t guest[];','extern uint8_t *guest;')

def model_flags(raw):
 import re
 names=['me1_math_dispatch_frame','me1_math_dispatch',*re.findall(r'^double (mth_\w+)\(',raw,re.M)]
 return ['-Dguest=t57_model_guest',*['-D'+name+'='+('t57_model_dispatch_frame' if name=='me1_math_dispatch_frame' else 't57_model_'+name) for name in names]]
