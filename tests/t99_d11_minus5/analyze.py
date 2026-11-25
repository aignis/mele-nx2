from pathlib import Path
import struct,json,re,hashlib,sys
bank=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
runs=json.loads((bank/'runs.json').read_text());by={x['label']:x for x in runs}
expected_hash='e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881'
assert all(x['frame_sha256']==expected_hash for x in runs)
def signed(v,bits=32):
 v &= (1<<bits)-1
 return v-(1<<bits) if v>>(bits-1) else v
def bfe(v,start,width):return signed(v>>start,width)
def med(a,b,c):return sorted([signed(a),signed(b),signed(c)])[1]
def gcn_case(r):
 count,old,actual,site,index,gx,gy,lane=r['record'][:8];assert count==1 and site in (0,1)
 v=dict(zip(r['extra_registers'],r['record'][8:]));a=v[301];b=v[302];flag=bool(v[335] & (1<<(v[272]&31)));zero=lane==0
 assert v[240]>lane and v[243]>v[272] and signed(a)<0
 assert flag==bool(v[350])
 # Original GCN at1b4,1bc,1c4..1e0. Inputs are observed before the arithmetic.
 x2=signed(v[347]);x3=signed(v[341]);x7=signed(v[343]);x10=signed(v[303]);x11=signed(v[340]);x8=bfe(a,0,13);x12=bfe(a,16,13);x13=bfe(b,0,13);x14=bfe(b,16,13)
 x18=1024 if zero else x7
 #1e8..21c: exact CNDMASK/add/sub sequence, then signed MED3 at220.
 x16=1024 if flag else x10
 x17=x3 if flag else x11
 x17=x16 if zero else x17
 x16=x18 if flag else x2
 x15=1024 if flag else x2
 x17=x16-x17
 x15=x15 if zero else x7
 x17+=x15
 prediction=med(x17,x16,x15)
 total=x8+prediction
 x8=med(0,total,2047)
 assert prediction==signed(v[372]) and total==signed(v[373]) and x8==signed(v[378])
 #234..258: second metadata component.
 x15=x8 if flag else x10
 x2=x8 if flag else x2
 x2=med(x15-x2+x8,x15,x8)
 x12=med(0,x12+x2,2047)
 #260..284: third component.
 x7=x12 if zero else x7
 x2=x8 if zero else x3
 x13=med(0,x13+med(x2-x7+x8,x8,x2),2047)
 #28c..2a0: fourth component.
 x14=med(0,x14+med(x12-x8+x13,x12,x13),2047)
 #2a8/2ac packed signed16,2b0/2b8 BFI with s22=e000e000.
 p2=(x13&65535)|((x14&65535)<<16);p7=(x8&65535)|((x12&65535)<<16)
 assert p7==v[441]
 mask=0xe000e000
 words=[(a&mask)|(p7&~mask),(b&mask)|(p2&~mask)]
 assert words[0]==v[449] and words[site]==actual
 return dict(address=r['address'],count=count,original_store_pc='0x2c0',machine_instruction='BUFFER_STORE_DWORDX2',site=site,workgroup=[gx,gy],lane=lane,row=v[272],bounds=[v[240],v[243]],negative_metadata_gate=True,row_mask=hex(v[335]),tested_bit=hex(1<<(v[272]&31)),row_bit_set=flag,input_dwords=[hex(a),hex(b)],signed_low13=bfe(a,0,13),prediction=prediction,sum_before_clamp=total,clamp_range=[0,2047],components_after_clamp=[x8,x12,x13,x14],expected_original_gcn_dwords=[hex(w) for w in words],actual_written_dword=hex(actual),previous_dword=hex(old),matches_original_GCN=True)
cases=[gcn_case(by[n]) for n in ['minus5','Vcenter']]
for n in ['baseline','U302','V302']:assert by[n]['record']==[0]*32
# Match decoded operation PCs against ORIGINAL captured machine words, not translated SPIR-V labels.
cap=Path('/home/icasula/e3-t8b-dirty-scanner-v10-20261124/bink-caps/flip_001.me1cap');f=cap.open('rb');h=struct.unpack('<6I',f.read(24));f.seek(h[3]*32,1);ranges=[]
for _ in range(h[4]):
 a,n=struct.unpack('<2Q',f.read(16));ranges.append((a,n,f.tell()));f.seek(n,1)
def word(a):
 b,n,o=next(x for x in ranges if x[0]<=a and a+4<=x[0]+x[1]);f.seek(o+a-b);return struct.unpack('<I',f.read(4))[0]
checks=[];log=Path('/home/icasula/e3-t78-bank-20261125a/stages-001.log')
pcs={11:[0x134,0x14c,0x1c4,0x1cc,0x1d0,0x1dc,0x1e0,0x220,0x228,0x22c,0x2ac,0x2b0,0x2b8,0x2c0],13:[0xab8,0xae4,0xb18,0xb54]};bases={11:0x56e39500,13:0x56e36e00}
for l in log.read_text().splitlines():
 m=re.match(r'T78_GCN n=(\d+) pc=([0-9a-f]+) op=(\w+).*raw=([0-9a-f]+)',l)
 if not m:continue
 d,pc,op,raw=int(m[1]),int(m[2],16),m[3],int(m[4],16)
 if d in pcs and pc in pcs[d]:
  assert word(bases[d]+pc)==raw
  detail=dict(dispatch=d,pc=hex(pc),op=op,raw=hex(raw));ctl=re.search(r'len=(\d+) ctl=([0-9a-f]+)',l)
  if int(ctl[1])==8:
   second=word(bases[d]+pc+4);detail['original_second_word']=hex(second)
   if op in ('BUFFER_LOAD_DWORDX2','BUFFER_STORE_DWORDX2'):
    # GcnDecodeContext overlays count/size on its control object; parse original bits.
    fields=dict(vaddr=second&255,vdata=(second>>8)&255,srsrc=(second>>16)&31,soffset=second>>24)
    assert fields==dict(vaddr=11,vdata=5 if op=='BUFFER_LOAD_DWORDX2' else 2,srsrc=0,soffset=128)
    assert raw&4095==0 and (raw>>12)&1==1 and (raw>>13)&1==0
    detail['original_mubuf_fields']=dict(fields,immediate_offset=0,offen=True,idxen=False)
   elif int(ctl[2],16)&0xffffffff==raw:
    assert second==int(ctl[2],16)>>32
  checks.append(detail)
assert len(checks)==sum(map(len,pcs.values())) and word(bases[11]+0x1d4)==0xe000e000
assert word(0x4f203380+8)==90 and word(0x4f203380+12)==51 and word(0x4f203380+128)==0x04002001
assert word(0x59fecaa8)==0xe000fffb
for r,case in zip([by['minus5'],by['Vcenter']],cases):
 c=r['record'];v=dict(zip(r['extra_registers'],c[8:]));offset=word(0x4f203380+4*(4+c[5]));gcn_address=0x59fbf400+8*(offset+v[240]*v[272]+c[7]);assert gcn_address+4*c[3]==int(r['address'],16);case['original_GCN_first_store_address']=hex(gcn_address)
selection={r['label']:r['samples']['303'] for r in json.loads(Path('/home/icasula/e3-t99-d13/probes.json').read_text())}
for ch in range(2):
 mask=selection['mask'][ch];delta=selection['delta'][ch];limit=selection['limit'][ch]
 raw=0xffffe000;candidate=((raw&mask)+delta)&0xffffffff;reject=limit<=candidate
 assert candidate==selection['candidate'][ch] and int(reject)==selection['predicate'][ch]==0
 selected=selection['fallback'][ch] if reject else raw
 assert selected==selection['selected'][ch] and selected&8191==selection['selected_low13'][ch]==0
result=dict(schema=1,frame_sha256=expected_hash,all_five_d11_frames_identical=True,d11=cases,control302=dict(U_stores=0,V_stores=0,note='Absence of observed d11 stores; no CPU writer inferred.'),original_machine_word_checks=checks,d13_selection=dict(channel_order='V,U',neighbor3_U_guest='0x59fecaa8',mask=hex(selection['mask'][1]),delta=selection['delta'][1],limit=selection['limit'][1],candidate=selection['candidate'][1],reject_predicate=bool(selection['predicate'][1]),selected=hex(selection['selected'][1]),selected_low13=selection['selected_low13'][1],neighbor_participates_as_zero=True,V_same_selected_zero=True),first_divergence=None,scope='No discrepancy in audited original GCN store arithmetic or selected d13 neighbor; no full GCN interpreter or decoder correctness claim.')
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');(out/'runs.json').write_text(json.dumps(runs,indent=2)+'\n');(out/'d13-selection.json').write_text(json.dumps(selection,indent=2)+'\n');print(json.dumps(result,indent=2))
