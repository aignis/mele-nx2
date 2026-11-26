from pathlib import Path
import struct,json,collections
b=Path(__file__).parent;d=b/'normal2'
def floats(p):return struct.unpack('<%df'%(p.stat().st_size//4),p.read_bytes())
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
v=floats(d/'t415-vb0.bin');m=floats(d/'draw-0027-shader-fe90e47d-buffer0-50c61b80.bin');idx=struct.unpack('<36H',(d/'t415-index.bin').read_bytes());positions=[]
for i in range(8):
 xyz=(*v[3*i:3*i+3],1.0);o=[]
 for j in range(4):
  q=f32(m[j]*xyz[0])
  for k in range(1,4):q=f32(f32(m[4*k+j]*xyz[k])+q)
  o.append(q)
 positions.append(o)
conditions={'w_le_0':lambda p:p[3]<=0,'z_lt_0':lambda p:p[2]<0,'z_gt_w':lambda p:p[2]>p[3]}
r={'method':'CPU evaluation of captured SPIR-V _0 FMul/FAdd matrix; float32 rounded per instruction, not GPU transform feedback','vertices':[{'input':v[3*i:3*i+3],'gl_Position':p} for i,p in enumerate(positions)],'indices':idx,'vertex_counts':{k:sum(f(p) for p in positions) for k,f in conditions.items()},'triangles_any_vertex':{k:sum(any(f(positions[j]) for j in idx[i:i+3]) for i in range(0,36,3)) for k,f in conditions.items()},'triangles_all_vertices':{k:sum(all(f(positions[j]) for j in idx[i:i+3]) for i in range(0,36,3)) for k,f in conditions.items()}}
r['experiments']=[json.loads(p.read_text()) for p in b.glob('*/result.json') if p.parent.name in ['normal2','noclip2','swap2','nodepth27','kill']]
(b/'analysis.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:r[k] for k in ['vertex_counts','triangles_any_vertex','triangles_all_vertices']}))
