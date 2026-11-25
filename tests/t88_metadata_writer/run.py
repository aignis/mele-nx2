from pathlib import Path
import subprocess,re,sys,os,json,hashlib,shutil
bank=Path(sys.argv[1]);src=Path(__file__).resolve().parent;tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin')
# Find the three original producer modules in retained T77 cache; never publish them.
for nm,h in [('d9','53f1d333'),('d10','931fd64a'),('d11','50707da1')]:
 f=next(Path('/home/icasula/e3-t77-bank-20261125a/stages-001/user-data').rglob('0x00000000'+h+'_0.spv'));b=f.read_bytes();b=b[b.index(bytes.fromhex('03022307')):];(bank/(nm+'.spv')).write_bytes(b)
 subprocess.run([str(tools/'spirv-dis'),str(bank/(nm+'.spv')),'-o',str(bank/(nm+'.spvasm'))],check=True)
# Exact target halfwords: Y neighbor4857 and control4832; UV neighbor1214/control1208.
configs=[('d9','ssbo_6_1',[4857,4832]),('d10','ssbo_6_1',[1214,1208]),('d11','ssbo_2',[4857//2,4832//2,(73440+1214)//2,(73440+1208)//2])]
rd=bank/(sys.argv[2] if len(sys.argv)>2 else 'instrumented');rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True);meta=[]
for nm,buffer,targets in configs:
 text=(bank/(nm+'.spvasm')).read_text();text=text.replace('               OpDecorate %ssbo_1 NonWritable','')
 # Original stores are retained bit for bit; a separate dead uniform tail records executions.
 lines=text.splitlines();defs={m[1]:l.split() for l in lines if (m:=re.match(r'\s*(%\w+) =',l))};new=[];constants={};pred={};block=None;sid=0;sites=[]
 def con(n):
  key='%watchc'+str(n);constants[key]=n;return key
 for line in lines:
  m=re.match(r'\s*(%\w+) = OpLabel',line)
  if m:block=m[1]
  m=re.match(r'\s*OpStore (%\w+) (%\w+)',line)
  if not m or m[1] not in defs or 'OpAccessChain' not in defs[m[1]] or '%'+buffer not in defs[m[1]]:
   new.append(line);continue
  ptr,value=m.groups();ix=defs[ptr][-1];typ=defs[ptr][3];bits=16 if 'u16' in typ else 32;tag=f'w{sid}';sid+=1;sites.append({'site':sid-1,'pointer':ptr,'index':ix,'value':value,'bits':bits})
  scalar='%u16_id' if bits==16 else '%u32_id'
  new.extend([f'%{tag}old = OpLoad {scalar} {ptr}',line,f'%{tag}old32 = '+('OpUConvert' if bits==16 else 'OpCopyObject')+f' %u32_id %{tag}old',f'%{tag}val32 = '+('OpUConvert' if bits==16 else 'OpCopyObject')+f' %u32_id {value}'])
  for rec,target in enumerate(targets):
   t=tag+'r'+str(rec);base=256+rec*8
   new.extend([f'%{t}cmp = OpIEqual %bool_id {ix} {con(target)}',f'OpSelectionMerge %{t}merge None',f'OpBranchConditional %{t}cmp %{t}hit %{t}merge',f'%{t}hit = OpLabel',f'%{t}counter = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 {con(base)}',f'%{t}count = OpAtomicIAdd %u32_id %{t}counter %u32_id_1 %u32_id_0 %u32_id_1',f'%{t}wg = OpLoad %u32vec3_id %gl_WorkGroupID',f'%{t}gx = OpCompositeExtract %u32_id %{t}wg 0',f'%{t}gy = OpCompositeExtract %u32_id %{t}wg 1',f'%{t}lv = OpLoad %u32vec3_id %gl_LocalInvocationID',f'%{t}lane = OpCompositeExtract %u32_id %{t}lv 0'])
   for k,v in enumerate([f'%{tag}old32',f'%{tag}val32',con(sid-1),ix,f'%{t}gx',f'%{t}gy',f'%{t}lane'],1):
    new.extend([f'%{t}p{k} = OpAccessChain %_ptr_StorageBuffer_u32_id %ssbo_1 %u32_id_0 {con(base+k)}',f'OpStore %{t}p{k} {v}'])
   new.extend([f'OpBranch %{t}merge',f'%{t}merge = OpLabel']);pred[block]='%'+t+'merge'
 text='\n'.join(new)+'\n'
 for label,last in pred.items():
  def phi(m):
   a=m[0].split()
   for k in range(5,len(a),2):
    if a[k]==label:a[k]=last
   return ' '.join(a)
  text=re.sub(r'^\s*%\w+ = OpPhi .*$',phi,text,flags=re.M)
 const=''.join(k+' = OpConstant %u32_id '+str(v)+'\n' for k,v in constants.items())
 text=re.sub(r'^(\s*%\w+ = OpFunction )',const+r'\1',text,count=1,flags=re.M)
 (rd/(nm+'.spvasm')).write_text(text)
 subprocess.run([str(tools/'spirv-as'),'--target-env','vulkan1.3',str(rd/(nm+'.spvasm')),'-o',str(rd/(nm+'.spv'))],check=True)
 subprocess.run([str(tools/'spirv-val'),'--target-env','vulkan1.3',str(rd/(nm+'.spv'))],check=True)
 meta.append({'shader':nm,'targets':targets,'sites':sites})
(bank/'instrumentation.json').write_text(json.dumps(meta,indent=2))
if rd.name=='baseline':
 for nm in ['d9','d10','d11']:shutil.copy2(bank/(nm+'.spv'),rd/(nm+'.spv'))
env=dict(os.environ,T87_PATCH=str(rd),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=240)
print('T88_REPLAY_OK')
