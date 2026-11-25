from pathlib import Path
import subprocess,re,sys,os,json,hashlib,shutil,struct
bank=Path(sys.argv[1]);tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin');results=[]
subprocess.run([str(tools/'spirv-dis'),str(bank/'d11-original.spv'),'-o',str(bank/'d11-original.spvasm')],check=True)
extra=[157,159,240,243,272,301,302,348,347,340,341,343,357,360,366,367,372,373,378,441,449,303,335,350]
configs=[('baseline',None),('minus5',0x59fecaa8),('Vcenter',0x59fe3b3c),('U302',0x59fecaa0),('V302',0x59fe3b30)]
for label,address in configs:
 rd=bank/label;rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True)
 if address is None:shutil.copy2(bank/'d11-original.spv',rd/'d11.spv')
 else:
  target=(address-0x59fbf400)//4;text=(bank/'d11-original.spvasm').read_text().replace('               OpDecorate %ssbo_1 NonWritable','');lines=text.splitlines();defs={m[1]:l.split() for l in lines if (m:=re.match(r'\s*(%\w+) =',l))};new=[];consts={};pred={};block=None;sid=0
  def con(n):
   k='%wc'+str(n);consts[k]=n;return k
  for line in lines:
   m=re.match(r'\s*(%\w+) = OpLabel',line)
   if m:block=m[1]
   m=re.match(r'\s*OpStore (%\w+) (%\w+)',line)
   if not m or m[1] not in defs or 'OpAccessChain' not in defs[m[1]] or '%ssbo_2' not in defs[m[1]]:new.append(line);continue
   ptr,val=m.groups();ix=defs[ptr][-1];tag='w'+str(sid);site=sid;sid+=1
   new.extend([f'%{tag}old = OpLoad %u32_id {ptr}',line,f'%{tag}match = OpIEqual %bool_id {ix} {con(target)}',f'%{tag}active = OpLogicalAnd %bool_id %{tag}match %wactive',f'OpSelectionMerge %{tag}merge None',f'OpBranchConditional %{tag}active %{tag}hit %{tag}merge',f'%{tag}hit = OpLabel',f'%{tag}counter = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 {con(256)}',f'%{tag}count = OpAtomicIAdd %u32_id %{tag}counter %u32_id_1 %u32_id_0 %u32_id_1',f'%{tag}wg = OpLoad %u32vec3_id %gl_WorkGroupID',f'%{tag}gx = OpCompositeExtract %u32_id %{tag}wg 0',f'%{tag}gy = OpCompositeExtract %u32_id %{tag}wg 1',f'%{tag}lv = OpLoad %u32vec3_id %gl_LocalInvocationID',f'%{tag}lane = OpCompositeExtract %u32_id %{tag}lv 0'])
   values=[f'%{tag}old',val,con(site),ix,f'%{tag}gx',f'%{tag}gy',f'%{tag}lane']
   if site<2:
    new.append(f'%{tag}bool350 = OpSelect %u32_id %350 %u32_id_1 %u32_id_0');values += ['%'+str(x) if x!=350 else '%'+tag+'bool350' for x in extra]
   else:values += ['%u32_id_0']*len(extra)
   for k,v in enumerate(values,1):new.extend([f'%{tag}p{k} = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 {con(256+k)}',f'OpStore %{tag}p{k} {v}'])
   new.extend([f'OpBranch %{tag}merge',f'%{tag}merge = OpLabel']);pred[block]='%'+tag+'merge'
  text='\n'.join(new)+'\n'
  for old,last in pred.items():
   def phi(m):
    a=m[0].split()
    for k in range(5,len(a),2):
     if a[k]==old:a[k]=last
    return ' '.join(a)
   text=re.sub(r'^\s*%\w+ = OpPhi .*$',phi,text,flags=re.M)
  constants=''.join(k+' = OpConstant %u32_id '+str(v)+'\n' for k,v in consts.items())+'%wfptr = OpTypePointer PushConstant %f32_id\n%wmagic = OpConstant %f32_id 12345.25\n'
  text=re.sub(r'^(\s*%\w+ = OpFunction )',constants+r'\1',text,count=1,flags=re.M)
  # Entry function label85, checked against retained module.
  assert '%85 = OpLabel' in text
  text=text.replace('%85 = OpLabel','%85 = OpLabel\n%wmp = OpAccessChain %wfptr %push_data %u32_id_0\n%wm = OpLoad %f32_id %wmp\n%wactive = OpFOrdEqual %bool_id %wm %wmagic',1)
  (rd/'d11.spvasm').write_text(text)
  subprocess.run([str(tools/'spirv-as'),'--target-env','vulkan1.3',str(rd/'d11.spvasm'),'-o',str(rd/'d11.spv')],check=True);subprocess.run([str(tools/'spirv-val'),'--target-env','vulkan1.3',str(rd/'d11.spv')],check=True)
 env=dict(os.environ,T87_PATCH=str(rd),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 if address is not None:env['T99_ON']='1'
 else:env.pop('T99_ON',None)
 with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=240)
 rgba=(rd/'present-0.rgba').read_bytes();reference=Path('/home/icasula/e3-t77-bank-20261125a/stages-001/present-0.rgba').read_bytes();assert rgba==reference,'Final frame drift'
 record=list(struct.unpack('<32I',(rd/'d11-record.bin').read_bytes()[1024:1152]));result=dict(label=label,address=hex(address) if address else None,frame_sha256=hashlib.sha256(rgba).hexdigest(),record=record,extra_registers=extra);results.append(result);(bank/'runs.json').write_text(json.dumps(results,indent=2));print(result,flush=True)
