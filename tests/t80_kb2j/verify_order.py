from pathlib import Path
import struct,json,sys
with Path(sys.argv[1]).open('rb') as f:
 h=struct.unpack('<6I',f.read(24));f.seek(32*h[3],1);values=None
 for _ in range(h[4]):
  a,n=struct.unpack('<2Q',f.read(16));off=f.tell()
  if a<=0x4f205400 and 0x4f205450<=a+n:
   f.seek(0x4f205400-a,1);values=struct.unpack('<20f',f.read(80))
  f.seek(off+n)
 assert values is not None
 assert abs(values[0]-1.402)<1e-6 and abs(values[6]-1.772)<1e-6
 assert values[2]==0 and values[4]==0
 Path(sys.argv[2]).write_text(json.dumps({'matrix':values,'gpu_channel0':2,'gpu_channel1':1,'YUV_component_indices':[0,1,2]},indent=2)+'\n')
