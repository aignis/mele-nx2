from pathlib import Path
import json,struct,sys,re,hashlib
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True);bank=Path('/home/icasula/e3-t103-lds');records=json.loads((bank/'lds.json').read_text());by={r['label']:r for r in records}
def vals(r):return dict(zip(r['extra_registers'],r['record'][8:]))
for r in records:
 assert r['record'][0]==1 and r['frame_sha256']=='e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881'
 v=vals(r);lane=v[157]
 assert v[462]==lane*16 and v[479]==lane*2 and v[484]==lane*2+1
 assert r['record'][5]*8==lane*16+8
 assert v[469]==v[460]|((v[459]&65535)<<16)
 assert v[476]==(v[303]&65535)|((v[458]&65535)<<16)
 # The originally encoded DS_WRITE2_B64 second pair at lane*16+8.
 assert r['record'][3:5]==[v[476],v[288]]
 assert [v[x] for x in [303,458,459,460,469,476]]==[0]*6
l,a,c=map(lambda k:vals(by[k]),['left302','above213','current303'])
assert (l[250],l[272],l[157])==(35,3,32) and (a[250],a[272],a[157])==(35,2,33) and (c[250],c[272],c[157])==(36,3,33)
assert c[270]==l[469] and c[271]==l[476] and c[283]==a[469]
# Current original DS_READ2_B32 uses base=16*lane-64 plus offsets13/14 *4.
reads=[16*33-64+13*4,16*33-64+14*4,16*33,16*33+12]
assert reads==[516,520,528,540]
cap=Path('/home/icasula/e3-t8b-dirty-scanner-v10-20261124/bink-caps/flip_001.me1cap');f=cap.open('rb');h=struct.unpack('<6I',f.read(24));f.seek(h[3]*32,1);rs=[]
for _ in range(h[4]):
 addr,n=struct.unpack('<2Q',f.read(16));rs.append((addr,n,f.tell()));f.seek(n,1)
def read(addr,n):
 base,size,o=next(x for x in rs if x[0]<=addr and addr+n<=x[0]+x[1]);f.seek(o+addr-base);return f.read(n)
for name,block in [('left302',302),('above213',213),('current303',303),('first0',0)]:
 v=vals(by[name]);raw=struct.unpack('<2I',read(0x59fec130+block*8,8));assert tuple([v[301],v[302]])==raw
# Verify original DS instruction bytes; decoded control is not treated as raw bytes.
pcs={0xd4:0xd8dc0e0d,0x100:0xd9d80000,0x108:0xd8d8000c,0x2dc:0xd9380100,0x2ec:0xbf8a0000};instructions=[]
for pc,word in pcs.items():
 actual=struct.unpack('<I',read(0x56e39500+pc,4))[0];assert actual==word;instructions.append(dict(pc=hex(pc),raw=hex(word)))
frames=json.loads(Path('/home/icasula/e3-t103-frames/frames.json').read_text());menu=next(x for x in frames if x['capture']==1686);assert menu['changed_pixels_vs_T77']<=40 and menu['max_delta']<=1
# Independently correlate Bink frame numbers of original snapshots002/003.
for k in [2,3]:
 ff=Path(f'/home/icasula/e3-t8b-dirty-scanner-v10-20261124/bink-caps/flip_{k:03d}.me1cap').open('rb');hh=struct.unpack('<6I',ff.read(24));ff.seek(hh[3]*32,1)
 for _ in range(hh[4]):
  base,n=struct.unpack('<2Q',ff.read(16));o=ff.tell()
  if base<=0x12b00a0c and 0x12b00a14<=base+n:
   ff.seek(o+0x12b00a0c-base);assert struct.unpack('<2I',ff.read(8))==(k+2,k+1);break
  ff.seek(n,1)
 else:raise AssertionError('Missing Bink counters')
result=dict(schema=1,candidate_status='BLOCKED_NO_JUSTIFIED_CORRECTION',production_changes=False,NRO_ready=False,first_demonstrated_divergence=None,preparation=dict(read_LDS_byte_addresses=reads,previous_iteration=35,current_iteration=36,left_block=302,above_block=213,left_meta_dwords=[hex(l[301]),hex(l[302])],above_meta_dwords=[hex(a[301]),hex(a[302])],left_signed_gate=False,above_signed_gate=True,actual_pred_inputs=[c[270],c[271],c[283]],all_zero=True,matching_original_DS_address_and_packing=True),original_instructions=instructions,frames=frames,blocker='No divergence in the checked input/DS preparation and original arithmetic; zero source state remains unexplained. No general renderer correction is supported by these measurements.',scope='Selected LDS producer/consumer chain; not a whole-shader reference. Isolated subsequent snapshots do not preserve GPU history.')
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');(out/'lds.json').write_text(json.dumps(records,indent=2)+'\n')
evidence=[]
for root in [bank,Path('/home/icasula/e3-t103-frames')]:
 for pp in sorted(root.rglob('*')):
  if pp.is_file() and pp.suffix in ['.log','.png']:evidence.append(dict(path=str(pp),sha256=hashlib.file_digest(pp.open('rb'),'sha256').hexdigest()))
(out/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(result,indent=2))
