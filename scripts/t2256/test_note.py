from pathlib import Path
import importlib.util,sys
W=Path(__file__).resolve().parents[2];spec=importlib.util.spec_from_file_location('preserve',Path(__file__).with_name('preserve_note.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=Path('/mnt/v/masseffect/me1-sw2/out/t2249-f3-abi2/noflagm2/guest_modules_synth.s');data=p.read_bytes();assert m.preserve(data)==data
for bad in [data+data,data.replace(b'CTX832',b'CTX831'),data.replace(b'.cpuabi,""',b'.cpuabi,"a"'),data+b'\nbl pf_bridge\n',data+b'\nbl _recomp_guest_context_v1\n']:
 try:m.preserve(bad)
 except ValueError:pass
 else:raise AssertionError('Accepted malformed contract or profiler')
print('PASS exact single note preserved byte-for-byte; duplicate, wrong ABI/attributes, profiler and ABI1 rejected')
