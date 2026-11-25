from pathlib import Path
import json,struct,hashlib,sys,re
bank=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True);repo=Path(__file__).resolve().parents[2];rd=bank/'instrumented'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Capture:
 def __init__(self,path):
  self.f=path.open('rb');h=struct.unpack('<6I',self.f.read(24));self.f.seek(32*h[3],1);self.ranges=[]
  for _ in range(h[4]):
   a,n=struct.unpack('<2Q',self.f.read(16));self.ranges.append((a,n,self.f.tell()));self.f.seek(n,1)
 def read(self,a,n):
  b,z,o=next(x for x in self.ranges if x[0]<=a and a+n<=x[0]+x[1]);self.f.seek(o+a-b);return self.f.read(n)
 def q(self,a):return struct.unpack('<Q',self.read(a,8))[0]
def buf(d,tag,slot):return next(rd.glob(f'd{d:02d}-{tag}{slot}-*.bin')).read_bytes()
targets=[('Y303',0x59fc19f2),('Y302',0x59fc19c0),('UV303',0x59fe3b3c),('UV302',0x59fe3b30)]
history=[]
for d,names in [(9,['Y303','Y302']),(10,['UV303','UV302']),(11,['Y303','Y302','UV303','UV302'])]:
 before=buf(d,'input',0);after=buf(d,'postinput',0)
 for k,name in enumerate(names):
  a=struct.unpack_from('<8I',before,1024+32*k);b=struct.unpack_from('<8I',after,1024+32*k);count=(b[0]-a[0])&0xffffffff
  row={'dispatch':d,'target':name,'effective_stores':count,'initial_counter':a[0],'final_counter':b[0]}
  if count:
   assert count==1
   row.update(previous_value=b[1],written_value=b[2],site=b[3],element_index=b[4],workgroup=[b[5],b[6]],lane=b[7])
  history.append(row)
look={(x['dispatch'],x['target']):x for x in history}
assert look[9,'Y303']['effective_stores']==look[10,'UV303']['effective_stores']==0
assert look[9,'Y302']['previous_value']==0 and look[9,'Y302']['written_value']==8
for name,site in [('Y303',6),('UV303',1)]:
 x=look[11,name];assert x['effective_stores']==1 and x['site']==site and x['previous_value']==x['written_value']==0xe000e000
assert all(look[d,name]['effective_stores']==0 for d,name in [(10,'UV302'),(11,'Y302'),(11,'UV302')])
# Same captured Bink instance, asset and frame chain, plus continuity snapshots.
continuity=[]
for serial in range(1,5):
 path=Path('/home/icasula/e3-t8b-dirty-scanner-v10-20261124/bink-caps')/f'flip_{serial:03d}.me1cap';c=Capture(path);prefix=struct.unpack('<7I',c.read(0x12b00a00,28))
 assert prefix[:3]==(2880,1620,399) and prefix[3:5]==(serial+2,serial+1)
 assert c.q(0x129e7e00+0x70)==0x12b00a00 and c.q(0x12b00a00+0x1c0)==0x12a73018 and c.q(0x12a73018+0xf0)==0x12b00a00
 continuity.append({'serial':serial,'frame_num':prefix[3],'last_frame_num':prefix[4],'words':{name:struct.unpack('<H',c.read(addr,2))[0] for name,addr in targets}})
 if serial==1:first=c
# Check the frame2 asset and ring2 linkage against original capture, not a new boot.
asset=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik').read_bytes();assert hashlib.sha256(asset).hexdigest()=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b';assert first.read(0x12b109f0,len(asset))==asset
texY=first.q(0x12a73018+0x380);texUV=first.q(0x12a73018+0x390);assert first.q(texY+0x18)==0x59906000 and first.q(texUV+0x18)==0x59d81800
ops=[]
for d,base,pc,opcode in [(9,0x56e34800,0x2500,0xe0102000),(10,0x56e37d00,0x16b4,0xe0102000),(11,0x56e39500,0x2c0,0xe0741000),(11,0x56e39500,0x7a8,0xe0781010)]:
 a,b=struct.unpack('<II',first.read(base+pc,8));assert a==opcode;ops.append({'dispatch':d,'shader_guest':hex(base),'pc':hex(pc),'machine_words':[hex(a),hex(b)]})
# Value histories from the actual metadata bindings, including same-value rewrites.
values=[]
for d in [9,10,11]:
 base=0x59fe31c0 if d==10 else 0x59fbf400
 for name,addr in targets:
  if (d==9 and not name.startswith('Y')) or (d==10 and not name.startswith('UV')):continue
  before=buf(d,'input',1);after=buf(d,'postinput',1);i=addr-base
  values.append({'dispatch':d,'target':name,'guest':hex(addr),'before_u16':struct.unpack_from('<H',before,i)[0],'after_u16':struct.unpack_from('<H',after,i)[0]})
# Instrumentation must preserve both metadata tables byte for byte vs retained T77.
metacontrol={}
for nm in ['d12-input1-59fbf400.bin','d13-input1-59fe31c0.bin']:
 old=Path('/home/icasula/e3-t77-bank-20261125a/stages-001')/nm;a=(rd/nm).read_bytes();b=old.read_bytes();assert a==b;metacontrol[nm]={'equal_bytes':len(a),'sha256':hashlib.sha256(a).hexdigest()}
visual={}
for name,ref in [('matched_baseline',bank/'baseline/present-0.rgba'),('retained_T77',Path('/home/icasula/e3-t77-bank-20261125a/stages-001/present-0.rgba'))]:
 a=(rd/'present-0.rgba').read_bytes();b=ref.read_bytes();visual[name]={'changed_pixels':sum(a[i:i+4]!=b[i:i+4] for i in range(0,len(a),4)),'max_delta':max(abs(x-y) for x,y in zip(a,b))}
assert visual['matched_baseline']['changed_pixels']==0
resources=json.loads((repo/'tests/t78_masks/results/resources.json').read_text());covering={}
for name,addr in targets:
 covered=[x for x in resources if x['written'] and not x['special'] and x['base']<=addr<addr+2<=x['base']+x['size']];assert {x['dispatch'] for x in covered}==({9,11} if name.startswith('Y') else {10,11});covering[name]=covered
r={'store_history':history,'bound_word_history':values,'original_store_operations':ops,'frame_continuity':continuity,'writable_covering_resources':covering,'metadata_control':metacontrol,'visual_control':visual,'bank_sha256':{x:sha(bank/x) for x in ['replay','rasterizer.cpp','shader_util.cpp']},'instrumentation_sha256':{x:sha(bank/'instrumented'/x) for x in ['d9.spv','d10.spv','d11.spv']},'QEMU_runs':0}
(out/'results.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(history,indent=2));print(visual)
