from pathlib import Path
import importlib.util
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t51_prepare',root/'tests/t51_fios_publication/prepare.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def generated(raw):
 start=raw.index('    if (str_eq(name, "qsort"))');end=raw.index('    /* narrow strings */',start)
 part=raw[start:end].replace('#if defined(__aarch64__)\n','#if defined(__aarch64__) || defined(ME1_QSORT_TEST)\n',1)
 return mod.generate(root,raw[:start]+part+raw[end:])
def stack_thunk():
 raw=Path('/home/icasula/e1-t40-evidence/corpus/guest_store_thunks.S').read_text();name='_lift_guest_store_2a65a67f6f923e5d';a=raw.index('.global '+name);b=raw.index('.size '+name,a);b=raw.index('\n',b)
 return '.text\n'+raw[a:b]+'\n.section .note.GNU-stack,"",%progbits\n'
