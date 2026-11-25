from pathlib import Path
import re,subprocess,os,json,sys
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);source=Path('/home/icasula/e3-t77-bank-20261125a');tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin');src=Path(__file__).resolve().parent

results=[]
for label,targets in [('sanity',[None,None]),('metadata',['803','704']),('low13',['1080','1121']),('shifted',['1339','1282']),('neighbor_index',['1070','984']),('neighbor_raw',['1145','1040']),('prediction',['1257','1214']),('weighted',['1324','1260']),('raw0', ['1093', '1001']),('raw1', ['1106', '1014']),('raw2', ['1119', '1027']),('raw3', ['1132', '1040']),('raw4', ['1145', '1055']),('raw5', ['1158', '1068']),('raw6', ['1171', '1083']),('raw7', ['1184', '1096']),('index0', ['1081', '989']),('index1', ['1094', '1002']),('index2', ['1107', '1015']),('index3', ['1120', '1028']),('index4', ['1133', '1043']),('index5', ['1146', '1056']),('index6', ['1159', '1071']),('index7', ['1172', '1084'])]:
 rd=bank/label;rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True)
 for nm,target in zip(['y','uv'],targets):
  text=(source/(nm+'.spvasm')).read_text()
  defs='%dbgptr = OpTypePointer Function %u32_id\n%dbginit = OpConstant %u32_id 305419896\n%dbgshift0 = OpConstant %u32_id 0\n%dbgshift1 = OpConstant %u32_id 8\n%dbgshift2 = OpConstant %u32_id 16\n%dbgshift3 = OpConstant %u32_id 24\n'
  text=text.replace('         %95 = OpFunction',defs+'         %95 = OpFunction')
  # Both retained shaders have entry95, label96.
  text=text.replace('         %96 = OpLabel','         %96 = OpLabel\n%dbgvar = OpVariable %dbgptr Function\nOpStore %dbgvar %dbginit')
  if target:
   pattern=r'(^\s*%'+target+r' = .*?$)';text,n=re.subn(pattern,lambda m:m[0]+'\nOpStore %dbgvar %'+target,text,flags=re.M);assert n==1
  count=[0]
  def store(m):
   k=count[0];count[0]+=1
   return f'%dbgv{k} = OpLoad %u32_id %dbgvar\n%dbgs{k} = OpShiftRightLogical %u32_id %dbgv{k} %dbgshift{k%4}\n%dbgb{k} = OpBitwiseAnd %u32_id %dbgs{k} %u32_id_255\n%dbgc{k} = OpCompositeConstruct %u32vec4_id %dbgb{k} %dbgb{k} %u32_id_0 %u32_id_0\nOpImageWrite {m[1]} {m[2]} %dbgc{k} None'
  text=re.sub(r'OpImageWrite (%[A-Za-z0-9_]+) (%[A-Za-z0-9_]+) %[A-Za-z0-9_]+ None',store,text)
  assert count[0]==(8 if nm=='y' else 4)
  (rd/(nm+'.spvasm')).write_text(text)
  subprocess.run([str(tools/'spirv-as'),'--target-env','vulkan1.3',str(rd/(nm+'.spvasm')),'-o',str(rd/(nm+'.spv'))],check=True)
  subprocess.run([str(tools/'spirv-val'),'--target-env','vulkan1.3',str(rd/(nm+'.spv'))],check=True)
 env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',T87_PATCH=str(rd),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 with (rd/'replay.log').open('w') as log:r=subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'stages-swap'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=log,stderr=log,timeout=240)
 assert r.returncode==0,(label,r.returncode)
 log=(rd/'replay.log').read_text();assert 'PATCHED y.spv 0' in log and 'PATCHED uv.spv 0' in log
 probes={}
 for nm,filename,x,y,stride,bpp in [('y','d12-image0-59906000.bin',1072,112,2880,1),('uv','d13-image0-59d81800.bin',536,56,1440,2)]:
  b=(rd/filename).read_bytes();channels=[]
  for ch in range(bpp):
   bs=[b[((y+k)*stride+x)*bpp+ch] for k in range(4)];channels.append({'bytes':bs,'u32':int.from_bytes(bytes(bs),'little')})
  probes[nm]=channels
 results.append({'label':label,'targets':targets,'probes':probes});(bank/'probes.json').write_text(json.dumps(results,indent=2));print(label,probes,flush=True)
