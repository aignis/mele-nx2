#!/usr/bin/env python3
"""Repeatable T626 gates. Real dump is read-only and optional via --coalesced.
E3 physical gate: capture the same 3D scene in Original / fixed720 / Original.
At vk_rasterizer.cpp Rasterizer::BeginRendering attachments, record CB image->info.size,
DB image.info.size, pitch/guest_size/format/addresses, last_cb_extent and
last_db_extent, viewport/scissor, sampled postprocess image extents, reciprocal
size constants and PM4 dispatch dimensions. Compare active rect AND allocation;
UI, movies and shadow maps have their own sizes. Applying config is not PASS for
720p targets; inspect full/half/quarter scene passes and transitions separately.
"""
from pathlib import Path
import argparse,ctypes,hashlib,json,os,struct,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--coalesced',type=Path);ap.add_argument('--guest-image',type=Path);args=ap.parse_args()
out=ROOT/'out/t626';out.mkdir(parents=True,exist_ok=True)
def run(cmd):subprocess.run(list(map(str,cmd)),check=True)
def fs(s,wide):
 b=(s+'\0').encode('utf-16le' if wide else 'ascii');return struct.pack('<i',-(len(s)+1) if wide else len(s)+1)+b
def archive(wide=True,modified=False,broken=False):
 entries=[('SystemSettings',[('ResX','1920'),('ResY','1080'),('ScreenPercentage','100.000000')]),('DynamicResolution',[('Enabled','TRUE'),('UseFixedScale','TRUE' if modified else 'FALSE'),('FixedScreenPercentage','66.67' if modified else '66.66')]),('DynamicResolution_4K',[('UseFixedScale','FALSE'),('FixedScreenPercentage','66.66')]),('Other',[('UseFixedScale','FALSE'),('Free','unchanged')])]
 b=struct.pack('<I',17)+fs('..\\..\\BIOGame\\Config\\Orbis-BIOEngine.ini',wide)+struct.pack('<I',len(entries))
 for section,pairs in entries:
  b+=fs(section,wide)+struct.pack('<I',len(pairs))
  for k,v in pairs:b+=fs(k,wide)+fs(v,wide)
 for i in range(16):b+=fs(f'untouched-{i}.ini',wide)+struct.pack('<I',0)
 return b
# Expose the production parser for adversarial and real-file roundtrips.
with tempfile.TemporaryDirectory(prefix='t626-') as tmp:
 t=Path(tmp);wrapper=t/'parser.c';wrapper.write_text('#include "'+str(ROOT/'runtime/bare/lift_resolution_config.h')+'"\nint transform(const unsigned char*s,size_t n,unsigned char*d,size_t c,size_t*o){return resolution_rewrite(s,n,d,c,o,0);}\n')
 run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared',wrapper,'-o',t/'parser.so'])
 lib=ctypes.CDLL(str(t/'parser.so'));lib.transform.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
 def transform(b,capacity=1048576):
  dst=ctypes.create_string_buffer(capacity);n=ctypes.c_size_t(999);ok=lib.transform(b,len(b),dst,capacity,ctypes.byref(n));return ok,dst.raw[:n.value]
 run(['cc','-std=c11','-D_GNU_SOURCE','-O2','-pthread',ROOT/'tests/t626/fios.c',ROOT/'runtime/switch/source/lift_overlay.c','-Wno-stringop-overflow','-o',t/'fios'])
 bad=[]
 for wide in [False,True]:
  original=archive(wide);expected=archive(wide,True);ok,result=transform(original);assert ok and result==expected
  source=t/f'source-{wide}';source.write_bytes(original);exp=t/f'expected-{wide}';exp.write_bytes(expected)
  for mode in [0,1,0]:run([t/'fios',source,source if mode==0 else exp,mode,0])
  for cut in range(len(original)):bad.append(original[:cut])
  for text,repl in [('1920','1280'),('1080','0720'),('TRUE','FAIL'),('ResX','ResZ'),('SystemSettings','SystemSettingz'),('UseFixedScale','UseFixedScalz')]:bad.append(original.replace(text.encode('utf-16le' if wide else 'ascii'),repl.encode('utf-16le' if wide else 'ascii'),1))
  bad.extend([original+b'\0',struct.pack('<I',18)+original[4:],struct.pack('<I',0xffffffff)+original[4:],original[:4]+struct.pack('<i',-0x80000000)+original[8:]])
  assert not transform(original,4)[0]
  source.write_bytes(original[:-1]);run([t/'fios',source,exp,1,1])
 for data in bad:
  ok,res=transform(data);assert not ok and not res
 # independent decoder for actual archive: verify only selected values change
 def decode(b):
  pos=0;values={}
  def count():
   nonlocal pos
   n=struct.unpack_from('<i',b,pos)[0];pos+=4;return n
  def string():
   nonlocal pos
   n=count();nbytes=-n*2 if n<0 else n;s=b[pos:pos+nbytes];pos+=nbytes;return s.decode('utf-16le' if n<0 else 'ascii').rstrip('\0')
  for _ in range(count()):
   f=string()
   for _ in range(count()):
    s=string()
    for _ in range(count()):
     k=string();v=string();values.setdefault((f,s,k),[]).append(v)
  assert pos==len(b);return values
 real={}
 if args.coalesced:
  b=args.coalesced.read_bytes();before=hashlib.sha256(b).hexdigest();ok,new=transform(b);assert ok
  a,z=decode(b),decode(new);changed={k:(a[k],z[k]) for k in a if a[k]!=z[k]};assert len(changed)==2
  assert all(k[1]=='DynamicResolution' and k[2] in ['UseFixedScale','FixedScreenPercentage'] for k in changed)
  # The FIOS facade also preserves the pre-existing legal-splash tweak, mapped
  # past the shorter UseFixedScale FString, consistently across every read.
  source=t/'real-source';source.write_bytes(b);exp=t/'real-expected'
  legacy_off=0x77442-2;served=bytearray(new);assert served[legacy_off:legacy_off+4]=='15'.encode('utf-16le')
  served[legacy_off:legacy_off+4]='01'.encode('utf-16le');exp.write_bytes(served)
  run([t/'fios',source,exp,1,0])
  assert args.coalesced.read_bytes()==b
  real={'sha256':before,'original_bytes':len(b),'virtual_bytes':len(new),'changes':{str(k):v for k,v in changed.items()}}
 run(['cc','-std=c11','-D_GNU_SOURCE','-O2','-Wall','-Wextra','-Werror',ROOT/'tests/t470_overlay_core_test.c',ROOT/'runtime/switch/source/lift_overlay.c','-o',t/'overlay-regression'])
 run([t/'overlay-regression'])
 run(['cc','-std=c11','-D_GNU_SOURCE','-O2','-pthread','-DME1_FIOS_TEST',ROOT/'tests/hle/fios_contract.c',ROOT/'runtime/bare/libc_shims.c','-o',t/'fios-regression'])
 run([t/'fios-regression'])
 # Model the exact guest single-precision VMULSS / VCVTTSS2SI sequence.
 f=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
 calc={str(p):[int(f(f(f(p)*f(.01))*n)) for n in (1920,1080)] for p in (66.66,66.67,100.0)}
 assert calc=={'66.66':[1279,719],'66.67':[1280,720],'100.0':[1920,1080]}
 guest={}
 if args.guest_image:
  image=args.guest_image.read_bytes()
  assert image[0x1df1bfe:0x1df1bfe+36]=='DynamicResolution\0'.encode('utf-16le')
  assert struct.unpack_from('<f',image,0x1d5fcc8)[0]==f(.01)
  code=image[0xe47c28:0xe47c93]
  for instruction in ['833d0187920100','833dcc86920100','c5fa1005c2869201','c5fa590d5a80f100']:
   assert bytes.fromhex(instruction) in code,instruction
  guest={'image_sha256':hashlib.sha256(image).hexdigest(),'fixed_scale_code_hex':code.hex(),'factor':f(.01)}
 evidence={'guest_binary':guest,'parser_rejections' :len(bad),'fios_boots':6,'guest_float_result':calc,'guest_reads':{'system':'0x148d210','dynamic':'0x1490a50','apply_each_frame':'0xe47c28..0xe47c93'},'real_archive':real,'physical_targets_validated':False}
 (out/'result.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence,indent=2))
