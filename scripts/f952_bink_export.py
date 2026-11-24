#!/usr/bin/env python3
"""Export direct f952 SPIR-V for an accepted ME1FRAME compute snapshot (no GPU)."""
import argparse, hashlib, json, os, re, resource, shlex, struct, subprocess, sys
from pathlib import Path

here=Path(__file__).resolve().parent
up=Path('/home/icasula/e3-t5-f952-20261123')
build=up/'build'
legacy=Path('/home/icasula/e3-t8b-nodrain-native-20261123')
validator=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin')
capture_default=up/'capture/generic-flip_001.me1cap'
profile_evidence=Path('/mnt/c/Users/halco/e2-f952-bink-20261124/rtx-vulkaninfo.txt')
expected_capture='72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90'
ap=argparse.ArgumentParser()
ap.add_argument('--dispatch',required=True,choices=[f'd{i:02}' for i in range(12)])
ap.add_argument('--capture',type=Path,default=capture_default)
ap.add_argument('--work',type=Path,default=Path('/home/icasula/e2-f952-d00-20261124'))
ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args()
a.work.mkdir(parents=True,exist_ok=True)
if a.out.exists() and any(a.out.iterdir()): raise SystemExit('output must be absent or empty')
a.out.mkdir(parents=True,exist_ok=True)
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(8<<20),b''): h.update(block)
 return h.hexdigest()
def execute(cmd,label,cwd=None,env=None,timeout=120):
 def no_core(): resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 r=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout,preexec_fn=no_core)
 (a.work/(label+'.log')).write_text(r.stdout+r.stderr)
 if r.returncode: raise RuntimeError(f'{label}: exit {r.returncode}: {(r.stdout+r.stderr)[-3000:]}')
 return r.stdout+r.stderr
device_text=profile_evidence.read_text(encoding='utf-8-sig')
required_device_lines=['deviceName        = NVIDIA GeForce RTX 2080 Ti','driverVersion     = 610.88.0.0 (2559967232)','subgroupSize                      = 32','minStorageBufferOffsetAlignment                 = 0x00000010','maxComputeSharedMemorySize                      = 49152']
for value in required_device_lines:
 if value not in device_text: raise RuntimeError('RTX capability evidence mismatch: '+value)
capture_sha=sha(a.capture)
if capture_sha!=expected_capture: raise SystemExit('capture SHA-256 differs from c7ffaabe')
execute([sys.executable,here/'f952_bink_snapshot.py','--capture',a.capture,'--dispatch',a.dispatch,'--out',a.work],'snapshot')
commands=json.loads((build/'compile_commands.json').read_text())
e=next(x for x in commands if x['file'].endswith('/shader_recompiler/recompiler.cpp'))
c=shlex.split(e['command']);c=c[:c.index('-o')]+['-c',str(here/'f952_bink_export.cpp'),'-o',str(a.work/'export.o')]
(a.work/'compile-command.json').write_text(json.dumps(c,indent=2)+'\n')
execute(c,'compile',cwd=build)
link=json.loads((legacy/'commands.json').read_text())[3]['command']
link=[str(a.work/'export.o') if x==str(legacy/'main.o') else str(a.work/'exporter') if x==str(legacy/'native-replay') else x for x in link]
(a.work/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
objects=[]
for name in link:
 if '/shader_recompiler/' in name and name.endswith('.o'):
  p=Path(name);p=p if p.is_absolute() else build/p
  objects.append(dict(path=str(p),sha256=sha(p)))
if not objects: raise RuntimeError('link recipe contains no f952 shader objects')
execute(link,'link',cwd=build)
spv=a.out/(a.dispatch+'_f952.spv');details=a.work/'details.tsv';push_path=a.work/'push.bin'
(a.work/'xdg').mkdir(exist_ok=True)
execute([a.work/'exporter',a.capture,a.work/'registers.bin',spv,details,push_path],'export',env=dict(os.environ,XDG_DATA_HOME=str(a.work/'xdg')))
execute([validator/'spirv-val','--target-env','vulkan1.3',spv],'spirv-val')
asm=a.work/(a.dispatch+'.spvasm')
execute([validator/'spirv-dis',spv,'-o',asm],'spirv-dis')
lines=asm.read_text().splitlines()
bindings={};sets={};pointers={};types={};variables={}
for line in lines:
 m=re.search(r'OpDecorate\s+(%\S+)\s+(Binding|DescriptorSet)\s+(\d+)',line)
 if m: (bindings if m[2]=='Binding' else sets)[m[1]]=int(m[3])
 m=re.match(r'\s*(%\S+)\s*=\s*OpTypePointer\s+(\w+)\s+(%\S+)',line)
 if m:pointers[m[1]]=(m[2],m[3])
 m=re.match(r'\s*(%\S+)\s*=\s*Op(TypeImage|TypeSampler|TypeArray)\s*(.*)',line)
 if m:types[m[1]]=(m[2],m[3].strip())
 m=re.match(r'\s*(%\S+)\s*=\s*OpVariable\s+(%\S+)\s+(UniformConstant|StorageBuffer)',line)
 if m:variables[m[1]]=(m[2],m[3])
if set(bindings)!=set(sets) or not set(bindings).issubset(variables):raise RuntimeError('unresolved reflected descriptor')
reflected={}
for var,binding in bindings.items():
 pointer,storage=variables[var]; pointed=pointers[pointer][1]
 row=dict(id=var,storage_class=storage,pointee=pointed)
 if pointed in types: row.update(type_opcode=types[pointed][0],type_operands=types[pointed][1])
 reflected.setdefault((sets[var],binding),[]).append(row)
rows=[line.split('\t') for line in details.read_text().splitlines()]
r=next(x for x in rows if x[0]=='runtime'); buffers=[x for x in rows if x[0]=='buffer'];images=[x for x in rows if x[0]=='image'];samplers=[x for x in rows if x[0]=='sampler']
out_bindings=[]
for x in buffers:
 i,kind,addr,size,written,formatted,sharp,adjust=map(int,x[1:]); special=kind!=0
 if kind not in (0,1): raise RuntimeError(f'unsupported non-guest buffer type {kind}; adapter supports only flatbuf')
 out_bindings.append(dict(set=0,binding=i,descriptor_type='flatbuf' if special else 'storage_buffer',guest_va=0 if special else f'0x{addr:x}',size_bytes=size,access='read_write' if written else 'read',format='raw',buffer_slot=i,buffer_type=kind,formatted=bool(formatted),sharp_index=sharp,alignment_offset_bytes=adjust))
next_binding=len(buffers)
for x in images:
 i,addr,size,written,sharp,df,nf,ty,w,h,depth,pitch,vkfmt=map(int,x[1:14]);name=x[14];tile=int(x[15]);count=int(x[16]);key=(0,next_binding)
 fmt={(1,4):'R8_UINT',(3,4):'RG8_UINT',(1,0):'R8_UNORM',(3,0):'RG8_UNORM',(4,4):'R32_UINT',(4,7):'R32_SFLOAT',(10,0):'RGBA8_UNORM',(10,4):'RGBA8_UINT'}.get((df,nf))
 if not fmt: raise RuntimeError(f'unsupported adapter image format data={df} number={nf} name={name}')
 out_bindings.append(dict(set=0,binding=next_binding,descriptor_type='storage_image' if written else 'sampled_image',guest_va=f'0x{addr:x}',size_bytes=size,access='read_write' if written else 'read',format=fmt,width=w,height=h,sharp_index=sharp,guest_data_format=df,guest_number_format=nf,guest_image_type=ty,dimensions=[w,h,depth],pitch=pitch,extent=[w,h,depth],vk_format=dict(value=vkfmt,name=name),tiling_index=tile,descriptor_count=count))
 next_binding+=count
for x in samplers:
 i,sharp,associated,inline=map(int,x[1:5]);out_bindings.append(dict(set=0,binding=next_binding,descriptor_type='sampler',guest_va=0,size_bytes=len(bytes.fromhex(x[5])),access='read',format='sampler',sharp_index=sharp,associated_image=associated,inline=bool(inline),raw_descriptor_hex=x[5]));next_binding+=1
expected={(x['set'],x['binding']) for x in out_bindings}
if expected!=set(reflected):raise RuntimeError(f'orphan bindings: metadata-only={sorted(expected-set(reflected))}; spv-only={sorted(set(reflected)-expected)}')
for x in out_bindings:
 vars=reflected[(x['set'],x['binding'])];x['spirv_variables']=vars
 if x['descriptor_type'] in ('storage_buffer','flatbuf'):
  if any(v['storage_class']!='StorageBuffer' for v in vars): raise RuntimeError('reflected buffer type mismatch')
 elif x['descriptor_type']=='sampler':
  if len(vars)!=1 or vars[0].get('type_opcode')!='TypeSampler': raise RuntimeError('reflected sampler type mismatch')
 else:
  if len(vars)!=1: raise RuntimeError('unexpected reflected image alias')
  v=vars[0];typ=v['pointee']
  while typ in types and types[typ][0]=='TypeArray': typ=types[typ][1].split()[0]
  if typ not in types or types[typ][0]!='TypeImage': raise RuntimeError('reflected image type mismatch')
  operands=types[typ][1].split()
  if len(operands)<7: raise RuntimeError('truncated OpTypeImage')
  expected_sampled='2' if x['descriptor_type']=='storage_image' else '1'
  if operands[5]!=expected_sampled: raise RuntimeError('reflected sampled/storage image mismatch')
  x['spirv_declared_image_type']=dict(sampled_type=operands[0],dimension=operands[1],depth=operands[2],arrayed=operands[3],multisampled=operands[4],sampled=operands[5],format=operands[6])
push=push_path.read_bytes()
if len(push)!=120:raise RuntimeError(f'wrong PushData size {len(push)}')
snapshot=json.loads((a.work/'snapshot.json').read_text())
registers=(a.work/'registers.bin').read_bytes()
user_data=list(struct.unpack_from('<16I',registers,0x2e40*4))
mask=int(r[9]);packed=list(struct.unpack_from('<16I',push,16));expected_ud=[user_data[i] for i in range(16) if mask & (1<<i)]
if mask>0xffff or packed[:len(expected_ud)]!=expected_ud or any(packed[len(expected_ud):]): raise RuntimeError('push user data does not match snapshot and ud_mask')
slots=[x['buffer_slot'] for x in out_bindings if 'buffer_slot' in x]
if len(slots)!=len(set(slots)) or any(slot>=40 for slot in slots): raise RuntimeError('invalid or duplicate buffer slot')
for x in out_bindings:
 if 'buffer_slot' in x and push[80+x['buffer_slot']]!=x['alignment_offset_bytes']: raise RuntimeError('push buffer offset mismatch')
profile=dict(max_viewport_width=32768,max_viewport_height=32768,max_shared_memory_size=49152,supported_spirv='0x00010600',subgroup_size=32,support_int8=True,support_int16=True,support_int64=True,support_float16=True,support_float64=True,supports_denorm_behavior_independence=True,supports_rounding_mode_independence=True,support_fp16_denorm_preserve=True,support_fp32_denorm_preserve=False,support_fp64_denorm_preserve=False,support_fp16_denorm_flush=False,support_fp32_denorm_flush=False,support_fp64_denorm_flush=False,support_fp16_round_to_zero=False,support_fp32_round_to_zero=True,support_fp64_round_to_zero=True,support_fp16_signed_zero_inf_nan_preserve=True,support_fp32_signed_zero_inf_nan_preserve=True,support_fp64_signed_zero_inf_nan_preserve=True,supports_image_load_store_lod=False,supports_native_cube_calc=False,supports_trinary_minmax=False,supports_buffer_fp32_atomic_min_max=False,supports_image_fp32_atomic_min_max=False,supports_buffer_int64_atomics=True,supports_shared_int64_atomics=True,supports_workgroup_explicit_memory_layout=True,supports_amd_shader_explicit_vertex_parameter=False,supports_fragment_shader_barycentric=True,has_broken_spirv_clamp=False,lower_left_origin_mode=False,needs_manual_interpolation=True,needs_lds_barriers=True,needs_buffer_offsets=True,needs_unorm_fixup=False,needs_clip_distance_emulation=True,supports_shader_stencil_export=False,storage_buffer_alignment=16)
no_oracle=['supports_denorm_behavior_independence','supports_rounding_mode_independence','support_fp16_denorm_preserve','support_fp32_denorm_preserve','support_fp64_denorm_preserve','support_fp16_denorm_flush','support_fp32_denorm_flush','support_fp64_denorm_flush','support_fp16_round_to_zero','support_fp32_round_to_zero','support_fp64_round_to_zero','support_fp16_signed_zero_inf_nan_preserve','support_fp32_signed_zero_inf_nan_preserve','support_fp64_signed_zero_inf_nan_preserve','has_broken_spirv_clamp','needs_manual_interpolation']
diff=dict(oracle='gcn_profile_default_metal, bank overrides subgroup=32, offsets=true, barycentric=true',changed={'max_viewport_width':[16384,32768],'max_viewport_height':[16384,32768],'max_shared_memory_size':[32768,49152],'support_float64':[False,True],'supports_buffer_int64_atomics':[False,True],'supports_shared_int64_atomics':[False,True],'supports_workgroup_explicit_memory_layout':[False,True],'supports_shader_stencil_export':[True,False],'needs_unorm_fixup':[True,False],'needs_clip_distance_emulation':[False,True],'needs_buffer_offsets':[False,True],'supports_fragment_shader_barycentric':[False,True]},f952_only={k:profile[k] for k in no_oracle},oracle_only={'supports_depth_clip_control':False,'needs_buffer_bounds_checks':True},device_limits_without_profile_field={'storage_buffer_alignment':16},bank_overrides={'subgroup_size':32,'needs_buffer_offsets':True,'supports_fragment_shader_barycentric':True})
meta=dict(dispatch=a.dispatch,source_snapshot=dict(path=str(a.capture),sha256=capture_sha,registers_sha256=sha(a.work/'registers.bin'),dcb=snapshot['dcb'],dword_offset=snapshot['dword_offset']),profile=profile,profile_device_evidence={'path':str(profile_evidence),'sha256':sha(profile_evidence),'device':'NVIDIA GeForce RTX 2080 Ti','driver_version_raw':2559967232},profile_diff_vs_oracle=diff,runtime_info=dict(code_addr=f'0x{int(r[1]):x}',code_address=f'0x{int(r[1]):x}',subgroup_size=32,workgroup_size=[int(x) for x in r[5:8]],user_data=user_data,code_size_bytes=int(r[2]),num_user_data=int(r[3]),num_allocated_vgprs=int(r[4]),workgroup=[int(x) for x in r[5:8]],lds_bytes=int(r[8]),user_data_mask=int(r[9]),flattened_user_data_dwords=int(r[10]),dispatch_grid=snapshot['dimensions']),push_data=dict(size_bytes=len(push),ud_mask=mask,ud_regs_offset=16,buf_offsets_offset=80,layout={'xoffset':0,'yoffset':4,'xscale':8,'yscale':12,'ud_regs':{'offset':16,'count':16,'type':'u32'},'buf_offsets':{'offset':80,'count':40,'type':'u8'}},payload_hex=push.hex(),buffer_alignment_bytes=16,provenance='Snapshot viewport registers, Info::PushUd and f952 page-aligned buffer offsets'),bindings=out_bindings,reflection=dict(unique_bindings=len(reflected),variables=len(bindings),orphan_metadata=0,orphan_spirv=0))
metadata=a.out/(a.dispatch+'_metadata.json');metadata.write_text(json.dumps(meta,indent=2)+'\n')
manifest=dict(dispatch=a.dispatch,upstream_revision='f952ac205b8b31f52e47c37a15e0b22b9558f2aa',source_files={x.name:sha(x) for x in [here/'f952_bink_export.cpp',here/'f952_bink_snapshot.py',here/'f952_bink_export.py']},profile_evidence_sha256=sha(profile_evidence),source_snapshot_sha256=capture_sha,spirv={'path':spv.name,'bytes':spv.stat().st_size,'sha256':sha(spv),'validation':'spirv-val --target-env vulkan1.3 PASS'},metadata={'path':metadata.name,'sha256':sha(metadata)},f952_shader_objects=objects,compile_command=c,link_command=link,spirv_tools={'spirv_val_sha256':sha(validator/'spirv-val'),'spirv_dis_sha256':sha(validator/'spirv-dis')},gpu_used=False)
(a.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'PASS {a.dispatch} bindings={len(reflected)} SPIR-V aliases={len(bindings)} source_objects={len(objects)} output={a.out}')
