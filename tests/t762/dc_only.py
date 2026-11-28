"""Scalar translation of 6fda3731 DC-only interpolation branch (SPIR-V IDs)."""
import struct
def dc_only(table,constants,bx,by,sub):
 t=struct.unpack('<'+str(len(table)//2)+'H',table);c=struct.unpack('<'+str(len(constants)//4)+'I',constants)
 width=c[2]*16;row=by*width;root=t[(by*c[2]+bx)*16+sub];out=[0]*64;stages=[]
 assert root>=0xe000
 def U(a):return a&0xffffffff
 def S(a):a=U(a);return a-2**32 if a>=2**31 else a
 def shr(a,n):return S(a)>>n
 def mul24(a,b,n):
  a=a&0xffffff;a=a-2**24 if a&0x800000 else a;return shr(U(a*b),n)
 # %1025..%1185: address adjacent DCs in decoder order, with edge clamps.
 p1025=row+(10&sub);p1026=p1025+6;p1033=U(p1025-2)
 p1043=min(S(c[17]|10),S(U((width-16 if (p1026&10)==0 else 0)+(p1026&0xfffffffa))))
 p1047=bx*16+(5&sub);p1050=U(p1047-1)&0xfffffff5
 left=p1047 if width<=p1050 else p1050
 p1061=(p1047+11)&0xfffffff5;right=p1047 if width<=p1061 else p1061
 p1068=max(0,S(U((p1033&0xfffffffa)-(width-16 if (p1033&10)==10 else 0))))
 lm=0 if width<=p1050 else 0xffffffff;rm=0 if width<=p1061 else 0xffffffff
 neighbors=[t[left+p1025]&lm,t[left+p1043]&lm,t[right+p1025]&rm,t[left+p1068]&lm,t[p1047+p1043],t[right+p1043]&rm,t[right+p1068]&rm,t[p1047+p1068]]
 def keep(v,fallback):return fallback if c[13]<=U(v+c[12]-root) else v
 a=keep(neighbors[0],root);b=keep(neighbors[2],root);top=keep(neighbors[4],root)&8191;bottom=keep(neighbors[7],root)&8191;dc=root&8191
 for x in range(8):
  shift=min(x,7-x)*8
  w1=struct.unpack('<I',struct.pack('<f',1.8752877669628503915526720225829e-30 if x<4 else 3.9723480597337561756787513802351e-34))[0]>>shift&255
  w2=struct.unpack('<I',struct.pack('<f',3.9723480597337561756787513802351e-34 if x<4 else 1.8752877669628503915526720225829e-30))[0]>>shift&255
  mid=mul24((a&8191)-dc,w1,7)+mul24((b&8191)-dc,w2,7)+dc
  dt=mul24((keep(neighbors[1],a)&8191)-top,w1,7)+mul24((keep(neighbors[5],b)&8191)-top,w2,7)-mid+top
  db=mul24((keep(neighbors[3],a)&8191)-bottom,w1,7)+mul24((keep(neighbors[6],b)&8191)-bottom,w2,7)-mid+bottom
  z=mid+4
  vals=[mul24(db,13,5)+z,mul24(db,9,5)+shr(dt,7)+z,mul24(db,3,4)+shr(dt,5)+z,mul24(db,7,6)+shr(dt,4)+z,mul24(dt,7,6)+shr(db,4)+z,mul24(dt,3,4)+shr(db,5)+z,mul24(dt,9,5)+shr(db,7)+z,mul24(dt,13,5)+z]
  for y,v in enumerate(vals):out[y*8+x]=max(0,min(255,shr(v,3)))
  stages.append(dict(x=x,weights=[w1,w2],mid=mid,dt=dt,db=db,before_shift3=vals))
 return dict(packed=root,neighbors=neighbors,pixels=out,columns=stages)
