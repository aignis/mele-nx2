"""Verify recorded hashes against actual CPU/GCN/specialization/SPIR-V sidecars."""
from pathlib import Path
import sys,json,hashlib,ctypes,re,collections
out=Path(sys.argv[1]).resolve();d=json.loads((out/'result.json').read_text());sha=lambda data:hashlib.sha256(data).hexdigest()
class Hash(ctypes.Structure):_fields_=[('low64',ctypes.c_uint64),('high64',ctypes.c_uint64)]
lib=ctypes.CDLL('libxxhash.so.0');lib.XXH3_128bits.argtypes=[ctypes.c_void_p,ctypes.c_size_t];lib.XXH3_128bits.restype=Hash
maps={};verifications=[];special=collections.Counter()
for row in d['runs']:
 root=out/row['name']/'trace';hashes={f.name:sha(f.read_bytes()) for f in root.glob('*') if f.is_file()};seen=set()
 for line in (out/row['name']/'trace.log').read_text().splitlines():
  f=dict(re.findall(r'(\w+)=([^ ]+)',line));key=(line.split()[0],f.get('op'),f.get('stage'),f.get('kind'),f.get('index'));assert key not in seen,key;seen.add(key)
  if line.startswith('T235_TRACE_BLOB'):
   data=(root/f['file']).read_bytes();h=lib.XXH3_128bits(data,len(data));assert f'{h.high64:016x}{h.low64:016x}'==f['hash'] and len(data)==int(f['bytes'])
  if line.startswith('T235_TRACE_STAGE'):
   data=(root/('shader-'+f['spirv']+'.spv')).read_bytes();h=lib.XXH3_128bits(data,len(data));assert f'{h.high64:016x}{h.low64:016x}'==f['spirv'];assert data[:4]==b'\x03\x02\x23\x07' and len(data)%4==0
  if row['name']=='baseline-1' and line.startswith('T235_TRACE_SPECIAL'):special[f['type']]+=1
 (out/row['name']/'artifact-sha256.json').write_text(json.dumps(hashes,sort_keys=True,indent=2)+'\n');maps[row['name']]=hashes
 if hashes==maps['baseline-1']:
  for name in hashes:assert (root/name).read_bytes()==(out/'baseline-1/trace'/name).read_bytes()
 assert len({x['sha256'] for x in row['images']})==1
 for image in row['images']:
  p=Path(image['path']);meta=json.loads(p.with_suffix('.json').read_text());assert meta['width']==1920 and meta['height']==1080;assert sha(p.read_bytes())==image['sha256'];image['metadata_path']=str(p.with_suffix('.json'));image['vk_format']=meta['format']
 text=(out/row['name']/'run.log').read_text(errors='replace');row['translate_ns']=sum(map(int,re.findall(r'T235_TRANSLATE[^\n]*translate_ns=(\d+)',text)));row['emit_ns']=sum(map(int,re.findall(r'T235_TRANSLATE[^\n]*emit_ns=(\d+)',text)));row['package_rejections']=re.findall(r'T235_PACKAGE rejected=([^ ]+)',text)
 verifications.append({'case':row['name'],'artifact_files':len(hashes),'actual_spirv_modules':sum(x.endswith('.spv') for x in hashes),'artifact_map_sha256':sha(json.dumps(hashes,sort_keys=True).encode()),'map_path':str(out/row['name']/'artifact-sha256.json'),'all_sidecars_equal_to_baseline_1':hashes==maps['baseline-1'],'logged_content_hashes_verified_against_actual_files':True,'equal_sidecars_checked_by_full_byte_comparison':hashes==maps['baseline-1']})
pairs=[]
for case in ['baseline','hit','reject']:
 aa=Path(next(x for x in d['runs'] if x['name']==case+'-1')['images'][0]['path']).read_bytes();bb=Path(next(x for x in d['runs'] if x['name']==case+'-2')['images'][0]['path']).read_bytes();idx=[i for i in range(0,len(aa),4) if aa[i:i+4]!=bb[i:i+4]]
 pairs.append({'case':case,'different_pixels':len(idx),'identical_bytes':aa==bb,'max_channel_delta':max((abs(aa[i+j]-bb[i+j]) for i in idx for j in range(4)),default=0)})
d['ordered_trace_logs_equal_to_baseline_1']=all((out/x['name']/'trace.log').read_bytes()==(out/'baseline-1/trace.log').read_bytes() for x in d['runs']);d['ordered_trace_sha256']=sha((out/'baseline-1/trace.log').read_bytes());d['artifact_verification']=verifications;d['within_case_RGBA_repeatability']=pairs;d['acceptance']='FAIL complete byte equality; no tolerance or excluded pixels';d['old_control_excluded']=True;d['unobserved_special_buffer_types_per_replay']=dict(special)
(out/'result.json').write_text(json.dumps(d,indent=2)+'\n');print([(x['case'],x['all_sidecars_equal_to_baseline_1']) for x in verifications]);print(pairs)
