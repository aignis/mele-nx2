from pathlib import Path
import re,subprocess,os,sys,json,hashlib,struct,shutil
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t99-bank');tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin');results=[]
extra=[157,159,250,272,270,271,282,283,288,301,302,303,306,307,308,458,459,460,469,476,462,479,484,236]
for label,lane,iteration in [('left302',32,35),('above213',33,35),('current303',33,36),('first0',0,0)]:
 rd=bank/label;rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True);text=(base/'d11-original.spvasm').read_text().replace('               OpDecorate %ssbo_1 NonWritable','')
 def con(n):return '%c'+str(n)
 constants={2,256,lane,iteration,*range(257,288)}
 constants=''.join(con(x)+' = OpConstant %u32_id '+str(x)+'\n' for x in constants)+'%fptr = OpTypePointer PushConstant %f32_id\n%magic = OpConstant %f32_id 12345.25\n'
 text=text.replace('         %84 = OpFunction',constants+'         %84 = OpFunction').replace('%85 = OpLabel','%85 = OpLabel\n%mp = OpAccessChain %fptr %push_data %u32_id_0\n%mv = OpLoad %f32_id %mp\n%active = OpFOrdEqual %bool_id %mv %magic',1)
 needle='               OpStore %485 %483';assert text.count(needle)==1
 code=['%old = OpLoad %u64_id %485',needle,'%lc = OpIEqual %bool_id %157 '+con(lane),'%ic = OpIEqual %bool_id %250 '+con(iteration),'%gc = OpIEqual %bool_id %159 '+con(2),'%a = OpLogicalAnd %bool_id %lc %ic','%b = OpLogicalAnd %bool_id %a %gc','%hit = OpLogicalAnd %bool_id %b %active','OpSelectionMerge %wmerge None','OpBranchConditional %hit %whit %wmerge','%whit = OpLabel','%counter = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 '+con(256),'%cnt = OpAtomicIAdd %u32_id %counter %u32_id_1 %u32_id_0 %u32_id_1','%oldv = OpBitcast %u32vec2_id %old','%old0 = OpCompositeExtract %u32_id %oldv 0','%old1 = OpCompositeExtract %u32_id %oldv 1','%newv = OpBitcast %u32vec2_id %483','%new0 = OpCompositeExtract %u32_id %newv 0','%new1 = OpCompositeExtract %u32_id %newv 1']
 values=['%old0','%old1','%new0','%new1','%484','%159','%157']+['%'+str(x) for x in extra]
 for k,v in enumerate(values,257):code += [f'%p{k} = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 {con(k)}',f'OpStore %p{k} {v}']
 code+=['OpBranch %wmerge','%wmerge = OpLabel'];text=text.replace(needle,'\n'.join(code))
 # Insertion exits122, but the loop's continuation has no Phi predecessor from122.
 (rd/'d11.spvasm').write_text(text);subprocess.run([str(tools/'spirv-as'),'--target-env','vulkan1.3',str(rd/'d11.spvasm'),'-o',str(rd/'d11.spv')],check=True);subprocess.run([str(tools/'spirv-val'),'--target-env','vulkan1.3',str(rd/'d11.spv')],check=True)
 env=dict(os.environ,T87_PATCH=str(rd),T99_ON='1',VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a',str(base/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=240)
 rgba=(rd/'present-0.rgba').read_bytes();assert rgba==Path('/home/icasula/e3-t77-bank-20261125a/stages-001/present-0.rgba').read_bytes()
 record=list(struct.unpack('<32I',(rd/'d11-record.bin').read_bytes()[1024:]));assert record[0]==1
 result=dict(label=label,record=record,extra_registers=extra,frame_sha256=hashlib.sha256(rgba).hexdigest());results.append(result);(bank/'lds.json').write_text(json.dumps(results,indent=2));print(result,flush=True)
