#!/usr/bin/env python3
"""Package exact native f952 output; never convert standalone gcn blobs."""
import argparse,ctypes,hashlib,json,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('generation',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
class Hash(ctypes.Structure):_fields_=[('low64',ctypes.c_uint64),('high64',ctypes.c_uint64)]
lib=ctypes.CDLL('libxxhash.so.0');lib.XXH3_128bits.argtypes=[ctypes.c_void_p,ctypes.c_size_t];lib.XXH3_128bits.restype=Hash
assert (a.generation/'profile.bin').is_file();a.output.mkdir(exist_ok=False)
rows=[];identity=None;receipt=[]
for source in sorted(a.generation.iterdir()):
 if source.suffix not in {'.bin','.spv','.meta','.key'} or source.name=='vkpc.bin':continue
 data=source.read_bytes();current=data[:65].rstrip(b'\0').decode();assert len(current)==64
 if identity is None:identity=current
 assert current==identity
 h=lib.XXH3_128bits(data,len(data));rows.append(f'{source.name}\t{len(data)}\t{h.high64:016x}{h.low64:016x}')
 shutil.copyfile(source,a.output/source.name);receipt.append({'file':source.name,'sha256':hashlib.sha256(data).hexdigest()})
(a.output/'native.tsv').write_text('ME1_F952_NATIVE_V1\n'+identity+'\n'+'\n'.join(rows)+'\n')
(a.output/'provenance.json').write_text(json.dumps({'source':str(a.generation),'files':receipt},indent=2))
print(len(rows),'native files')
