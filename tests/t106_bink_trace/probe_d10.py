from pathlib import Path
import subprocess,re,sys,os,json,hashlib,shutil,struct
bank=Path(sys.argv[1]);tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin');subprocess.run([str(tools/'spirv-dis'),str(bank/'d10-original.spv'),'-o',str(bank/'d10-original.spvasm')],check=True);results=[]
tracked=[2011,271,453,1924,1925,1991,1997,1998,1999,2000,1979,1985,241,254,1993,1996,1544,1705,1718,1731]
booleans={453,1925,1999,2000}
for label,groupx in [('baseline',None),('block302',32),('block303',33)]:
 rd=bank/label;rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True)
 if groupx is None:shutil.copy2(bank/'d10-original.spv',rd/'d10.spv')
 else:
  s=(bank/'d10-original.spvasm').read_text().replace('               OpDecorate %ssbo_1 NonWritable','')
  defs='%wptr = OpTypePointer Function %u32_id\n%winit = OpConstant %u32_id 4294967295\n%wfptr = OpTypePointer PushConstant %f32_id\n%wmagic = OpConstant %f32_id 12345.25\n'+''.join(f'%wc{x} = OpConstant %u32_id {x}\n' for x in [groupx,3,*range(256,288)])
  s=s.replace('        %108 = OpFunction',defs+'        %108 = OpFunction')
  entry=''.join(f'%wv{x} = OpVariable %wptr Function\n' for x in tracked)+''.join(f'OpStore %wv{x} %winit\n' for x in tracked)+'%wmp = OpAccessChain %wfptr %push_data %u32_id_0\n%wm = OpLoad %f32_id %wmp\n%wactive = OpFOrdEqual %bool_id %wm %wmagic\n'
  s=s.replace('        %109 = OpLabel','        %109 = OpLabel\n'+entry)
  for x in tracked:
   add=f'\nOpStore %wv{x} %{x}'
   if x in booleans:add=f'\n%wb{x} = OpSelect %u32_id %{x} %u32_id_1 %u32_id_0\nOpStore %wv{x} %wb{x}'
   s,n=re.subn(r'(^\s*%'+str(x)+r' = .*?$)',lambda m:m[0]+add,s,flags=re.M);assert n==1,x
  code=[f'%wgx = OpIEqual %bool_id %243 %wc{groupx}','%wgy = OpIEqual %bool_id %245 %wc3','%wl = OpIEqual %bool_id %241 %u32_id_0','%wa = OpLogicalAnd %bool_id %wgx %wgy','%wb = OpLogicalAnd %bool_id %wa %wl','%wh = OpLogicalAnd %bool_id %wb %wactive','OpSelectionMerge %wmerge None','OpBranchConditional %wh %whit %wmerge','%whit = OpLabel','%wp = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 %wc256','%count = OpAtomicIAdd %u32_id %wp %u32_id_1 %u32_id_0 %u32_id_1']
  for i,x in enumerate(tracked,257):code += [f'%wr{x} = OpLoad %u32_id %wv{x}',f'%wp{i} = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 %wc{i}',f'OpStore %wp{i} %wr{x}']
  code += ['OpBranch %wmerge','%wmerge = OpLabel','OpReturn'];assert s.count('OpReturn')==1;s=s.replace('OpReturn','\n'.join(code))
  (rd/'d10.spvasm').write_text(s);subprocess.run([str(tools/'spirv-as'),'--target-env','vulkan1.3',str(rd/'d10.spvasm'),'-o',str(rd/'d10.spv')],check=True);subprocess.run([str(tools/'spirv-val'),'--target-env','vulkan1.3',str(rd/'d10.spv')],check=True)
 env=dict(os.environ,T87_PATCH=str(rd),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 if groupx is not None:env['T106_ON']='1'
 with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=240)
 rgba=(rd/'present-0.rgba').read_bytes();assert rgba==Path('/home/icasula/e3-t77-bank-20261125a/stages-001/present-0.rgba').read_bytes()
 rec=list(struct.unpack('<32I',(rd/'d10-record.bin').read_bytes()[1024:]));results.append(dict(label=label,count=rec[0],registers=dict(zip(tracked,rec[1:])),hash=hashlib.sha256(rgba).hexdigest()));(bank/'probes.json').write_text(json.dumps(results,indent=2));print(results[-1],flush=True)
