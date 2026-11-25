
from pathlib import Path
import struct,re,json,hashlib,sys,shutil
root=Path(sys.argv[1]);repo=Path(__file__).resolve().parents[2];out=Path(__file__).parent/'results';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
log=(root/'stages-001.log').read_text()
manifest=json.loads(Path('/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json').read_text())
def captured(addr,n):
 q=next(x for x in manifest['ranges'] if x['guest']<=addr and addr+n<=x['guest']+x['size'])
 off=q['file_offset']+addr-q['guest']
 with open(manifest['capture'],'rb') as f:f.seek(off);return f.read(n),off
resources=[dict(dispatch=int(n),slot=int(s),base=int(b,16),size=int(z),stride=int(st),written=int(w),special=int(sp)) for n,s,b,z,st,w,sp in re.findall(r'T78_RESOURCE n=([0-9]+) slot=([0-9]+) base=([0-9a-f]+) size=([0-9]+) stride=([0-9]+) written=([0-9]+) special=([0-9]+)',log)]
words=[]
for addr in [0x59ff99e8,0x5a98901c,0x5abf394c]:
 raw,off=captured(addr,4);assert raw==bytes(4)
 history=[dict(dispatch=int(n),value=int(v,16)) for n,v in re.findall(r'T78_WORD n=([0-9]+) address='+format(addr,'x')+r' value=([0-9a-f]+)',log)]
 assert [x['dispatch'] for x in history]==list(range(18)) and all(x['value']==0 for x in history)
 covering=[x for x in resources if not x['special'] and x['base']<=addr and addr+4<=x['base']+x['size']]
 assert all(not x['written'] for x in covering)
 words.append(dict(address=hex(addr),capture_file_offset=off,initial_hex=raw.hex(),history=history,covering_bindings=covering,observed_origin='Initial capture word imported into Vulkan backing; no replay writer identified in covered packet/resource routes.',last_writer_before_capture='Not observable in this capture.'))
# Read original shader SRT descriptors directly from the capture, independently of flattened SPIR-V resources.
srt=[]
for n in [9,10,12,13]:
 ud={int(k):int(v,16) for k,v in re.findall('T78_UD n='+str(n)+r' slot=([0-9]+) value=([0-9a-f]+)',log)}
 ptr=ud[12]|ud[13]<<32
 for k in ([12,24,28] if n==9 else [8,20,24] if n==10 else [0,4,8]):
  raw,off=captured(ptr+k*4,16);a=struct.unpack('<4I',raw);base=a[0]|((a[1]&255)<<32);stride=(a[1]>>16)&16383
  srt.append(dict(dispatch=n,user_s12_s13=hex(ptr),smrd_offset_dwords=k,guest=hex(ptr+k*4),raw_dwords=[hex(v) for v in a],buffer_base_40bit=hex(base),stride=stride,num_records=a[2],note='40-bit base matches original AmdGpu::Buffer layout; high padding bits are not guest address bits.'))
# Mask address chain checked against raw GCN format loads (idxen=1, offen=0).
ybase=0x59ff50c0;uvbase=0x5a984730;idx=33+90*3
def u32(a):return struct.unpack('<I',captured(a,4)[0])[0]
yp=u32(ybase+idx*4);up=u32(uvbase+idx*4);vp=u32(uvbase+(idx+633420)*4)
assert ybase+yp*4==0x59ff99e8 and uvbase+up*4==0x5a98901c and uvbase+(633420+vp)*4==0x5abf394c
address_check=dict(group=[33,3],linear=idx,Y=dict(pointer=yp,mask=hex(ybase+yp*4),original_pointer_load_pc='0x50',original_mask_load_pc='0x78'),UV=dict(U_pointer=up,V_pointer=vp,component_dword_offset=633420,original_pointer_load_pcs=['0x6c','0x74'],original_mask_load_pc='0xcc'),independent_reference='Captured original GCN bytes decoded with upstream f952 decoder, raw SRT V# descriptors and CPU reads of the same capture. Not a PS4-correct codec oracle.')
# Cross-check decisive decoded load PCs against original captured machine words.
original_checks=[]
for dispatch,pcs in [(12,[0x50,0x78]),(13,[0x6c,0x74,0xcc])]:
 code=(root/'stages-001'/('d%02d-original-gcn.bin'%dispatch)).read_bytes()
 for pc in pcs:
  low,high=struct.unpack_from('<II',code,pc)
  assert low==0xe0002000
  assert ((high>>16)&31)==4 # srsrc4 => s16:s19
  original_checks.append(dict(dispatch=dispatch,pc=hex(pc),raw=[hex(low),hex(high)],idxen=bool(low&(1<<13)),offen=bool(low&(1<<12)),immediate_offset=low&4095,srsrc_sgpr_base=((high>>16)&31)*4))
(out/'original-load-words.json').write_text(json.dumps(original_checks,indent=2))
# Check every observed DMA/EOP/EOS target against mask words.
packets=json.loads(Path('/home/icasula/e3-t8b-flip001-diag-20261123/packets.json').read_text());cp=[]
for p in packets:
 a=[int(v,16) for v in p['data']];op=int(p['op'],16)
 if op==0x50:address=a[3]|a[4]<<32;size=a[5]&0x1fffff
 elif op in [0x47,0x48]:address=a[1]|(a[2]&65535)<<32;size=8 if op==0x47 else 4
 elif op==0x46 and len(a)>=3:address=a[1]|a[2]<<32;size=128 # conservative query span
 else:continue
 hit=any(address<=int(w['address'],16)<address+size for w in words);assert not hit
 cp.append(dict(dword=p['dword'],opcode=p['op'],destination=hex(address),bytes_upper_bound=size,overlaps_mask=False))
controls={}
for frame in ['001','1686']:
 a=(root/('stages-'+frame)/'present-0.rgba').read_bytes();b=Path('/home/icasula/e3-t72-bank-20261125a/stages-'+frame+'/present-0.rgba').read_bytes()
 controls[frame]=dict(changed_pixels=sum(a[i:i+4]!=b[i:i+4] for i in range(0,len(a),4)),max_delta=max(abs(x-y) for x,y in zip(a,b)))
 assert (a==b) if frame=='001' else (controls[frame]['changed_pixels']<=40 and controls[frame]['max_delta']<=1)
for name,data in [('word-provenance',words),('raw-srt',srt),('original-gcn-address-check',address_check),('cp-target-audit',cp),('controls',controls),('resources',resources)]:(out/(name+'.json')).write_text(json.dumps(data,indent=2))
# Retain full decoded original GCN for all dispatches plus bindings and words.
(out/'trace.log').write_text('\n'.join(l for l in log.splitlines() if l.startswith(('T78_','T72_DISPATCH')))+'\n')
for n in [9,10,12,13]:
 p=root/'stages-001'/('d%02d-original-gcn.bin'%n);assert p.exists()
shutil.copy2(root/'commands.json',out/'commands.json')
(out/'identity.json').write_text(json.dumps(dict(base='4d323e05',parent='1d392b11',binary_sha256=sha(root/'stages-replay'),generated_sha256=sha(root/'stages-rasterizer.cpp'),bank_script_sha256=sha(Path(__file__).parent/'trace.py'),original_gcn={p.name:sha(p) for p in (root/'stages-001').glob('*original-gcn.bin')},capture_sha256=manifest['sha256'],scope='Replay-only provenance; pre-capture producer and semantic correctness of encoded masks are not established.'),indent=2))
(out/'hashes.json').write_text(json.dumps({p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='hashes.json'},indent=2))
print('T78_PASS initial_zero_words=3 samples=54 writable_overlaps=0',controls)
