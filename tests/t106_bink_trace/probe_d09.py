from pathlib import Path
import subprocess,re,sys,os,json,hashlib,shutil,struct
bank=Path(sys.argv[1]);rd=bank/os.environ.get('T106_D09_LABEL','probe');rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True)
tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin')
subprocess.run([str(tools/'spirv-dis'),str(bank/'d09-original.spv'),'-o',str(bank/'d09-original.spvasm')],check=True)
s=(bank/'d09-original.spvasm').read_text().replace('               OpDecorate %ssbo_1 NonWritable','')
if os.environ.get('T106_BFE_PROBE'):
 s=s.replace('%ud_2 %u32_id_14 %u32_id_64','%ud_2 %u32_id_14 %u32_id_14').replace('%ud_2 %u32_id_14 %u32_id_78','%ud_2 %u32_id_14 %u32_id_14')
tracked=[3208,3188,3183,3159,3173,2696,2689,2470,2458,2459,2484,2486,2463,2468,2509,2511,2540,2542,2544,2546,2557,2559,2561,2563,2574,2576,2578,2580]
booleans={2470,2458,2459}
floats={2463,2468,2509,2511}
defs='%wptr = OpTypePointer Function %u32_id\n%winit = OpConstant %u32_id 4294967295\n%wfptr = OpTypePointer PushConstant %f32_id\n%wmagic = OpConstant %f32_id 12345.25\n'+''.join(f'%wc{x} = OpConstant %u32_id {x}\n' for x in [1040,112,*range(256,288)])
s=s.replace('        %111 = OpFunction',defs+'        %111 = OpFunction')
entry=''.join(f'%wv{x} = OpVariable %wptr Function\n' for x in tracked)+''.join(f'OpStore %wv{x} %winit\n' for x in tracked)+'%wmp = OpAccessChain %wfptr %push_data %u32_id_0\n%wm = OpLoad %f32_id %wmp\n%wactive = OpFOrdEqual %bool_id %wm %wmagic\n'
s,n=re.subn(r'(%\d+ = OpLabel)',lambda m:m[0]+'\n'+entry,s,count=1);assert n==1
for x in tracked:
 add=f'\nOpStore %wv{x} %{x}'
 if x in floats:add=f'\n%wf{x} = OpBitcast %u32_id %{x}\nOpStore %wv{x} %wf{x}'
 if x in booleans:add=f'\n%wb{x} = OpSelect %u32_id %{x} %u32_id_1 %u32_id_0\nOpStore %wv{x} %wb{x}'
 pattern=r'(^\s*%'+str(x)+r' = .*?$)';m=re.search(pattern,s,flags=re.M);assert m,x
 if 'OpPhi ' in m[0]:
  end=m.end();tail=s[end:].splitlines(True);extra=''
  for line in tail:
   if not line.strip() or 'OpPhi ' in line:extra+=line
   else:break
  at=end+len(extra);s=s[:at]+add+'\n'+s[at:]
 else:s=s[:m.end()]+add+s[m.end():]
code=['%wx = OpIEqual %bool_id %3201 %wc1040','%wy = OpIEqual %bool_id %3178 %wc112','%wa = OpLogicalAnd %bool_id %wx %wy','%wh = OpLogicalAnd %bool_id %wa %wactive','OpSelectionMerge %wmerge None','OpBranchConditional %wh %whit %wmerge','%whit = OpLabel','%wp = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 %wc256','%count = OpAtomicIAdd %u32_id %wp %u32_id_1 %u32_id_0 %u32_id_1']
for i,x in enumerate(tracked,257):code += [f'%wr{x} = OpLoad %u32_id %wv{x}',f'%wp{i} = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 %wc{i}',f'OpStore %wp{i} %wr{x}']
code+=['OpBranch %wmerge','%wmerge = OpLabel']
needle='               OpImageWrite %3226 %3224 %3227 None';assert needle in s;s=s.replace(needle,needle+'\n'+'\n'.join(code))
(rd/'d09.spvasm').write_text(s);subprocess.run([str(tools/'spirv-as'),'--target-env','vulkan1.3',str(rd/'d09.spvasm'),'-o',str(rd/'d09.spv')],check=True);subprocess.run([str(tools/'spirv-val'),'--target-env','vulkan1.3',str(rd/'d09.spv')],check=True)
env=dict(os.environ,T106_ON='1',T87_PATCH=str(rd),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=90)
rec=list(struct.unpack('<32I',(rd/'d09-record.bin').read_bytes()[1024:]));result=dict(count=rec[0],registers=dict(zip(tracked,rec[1:])),hash=hashlib.sha256((rd/'present-0.rgba').read_bytes()).hexdigest());(bank/'probe.json').write_text(json.dumps(result,indent=2));print(result)
