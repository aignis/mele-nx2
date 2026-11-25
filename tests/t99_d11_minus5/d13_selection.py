from pathlib import Path
import re,subprocess,os,json,sys,shutil,hashlib
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t77-bank-20261125a');tools=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530/validator/usr/bin')
results=[]
mode=sys.argv[2] if len(sys.argv)>2 else 'core'
targets=[('mask','1106'),('delta','1109'),('limit','1103'),('candidate','1139'),('selected','1169'),('fallback','1146'),('selected_low13','1181'),('predicate','t99pred')]
for label,target in targets:
 rd=bank/label;rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True);shutil.copy2(base/'y.spv',rd/'y.spv')
 text=(base/'uv.spvasm').read_text()
 defs='%dbgfptr = OpTypePointer PushConstant %f32_id\n%dbgmagic = OpConstant %f32_id 12345.25\n%dbgptr = OpTypePointer Function %u32_id\n%dbginit = OpConstant %u32_id 305419896\n'+''.join(f'%dbgshift{k} = OpConstant %u32_id {8*k}\n' for k in range(4))
 text=text.replace('         %95 = OpFunction',defs+'         %95 = OpFunction').replace('         %96 = OpLabel','         %96 = OpLabel\n%dbgvar = OpVariable %dbgptr Function\nOpStore %dbgvar %dbginit\n%dbgmp = OpAccessChain %dbgfptr %push_data %u32_id_0\n%dbgm = OpLoad %f32_id %dbgmp\n%dbgactive = OpFOrdEqual %bool_id %dbgm %dbgmagic')
 text=text.replace('       %1153 = OpULessThanEqual %bool_id %1103 %1139','       %1153 = OpULessThanEqual %bool_id %1103 %1139\n%t99pred = OpSelect %u32_id %1153 %u32_id_1 %u32_id_0')
 if target:
  text,n=re.subn(r'(^\s*%'+target+r' = .*?$)',lambda m:m[0]+'\nOpStore %dbgvar %'+target,text,flags=re.M);assert n==1
 for k,ptr in enumerate([1334,1337,1340,1343,1346,1349,1352,1355]):
  text,n=re.subn(r'OpStore %'+str(ptr)+r' %\d+',lambda m:f'%dbgl{k} = OpLoad %u32_id %dbgvar\n%dbgp{k} = OpSelect %u32_id %dbgactive %dbgl{k} '+m[0].split()[-1]+f'\nOpStore %{ptr} %dbgp{k}',text);assert n==1
 matches=list(re.finditer(r'OpImageWrite (%\w+) (%\w+) %\w+ None',text));assert len(matches)==4
 pairs=[(1377,1382),(1390,1395),(1399,1404),(1408,1413)];count=[0]
 def emit(m):
  k=count[0];count[0]+=1;a,b=pairs[k]
  return f'%dbgR{k} = OpShiftRightLogical %u32_id %{a} %dbgshift{k}\n%dbgG{k} = OpShiftRightLogical %u32_id %{b} %dbgshift{k}\n%dbgRb{k} = OpBitwiseAnd %u32_id %dbgR{k} %u32_id_255\n%dbgGb{k} = OpBitwiseAnd %u32_id %dbgG{k} %u32_id_255\n%dbgC{k} = OpCompositeConstruct %u32vec4_id %dbgRb{k} %dbgGb{k} %u32_id_0 %u32_id_0\n%dbgO{k} = OpSelect %u32vec4_id %dbgactive %dbgC{k} {m[0].split()[3]}\nOpImageWrite {m[1]} {m[2]} %dbgO{k} None'
 text=re.sub(r'OpImageWrite (%\w+) (%\w+) %\w+ None',emit,text)
 (rd/'uv.spvasm').write_text(text)
 for tool,args in [('spirv-as',['-o',str(rd/'uv.spv')]),('spirv-val',[])]:
  inp=rd/('uv.spvasm' if tool=='spirv-as' else 'uv.spv');subprocess.run([str(tools/tool),'--target-env','vulkan1.3',str(inp),*args],check=True)
 env=dict(os.environ,T96_PROBE='1',VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',T87_PATCH=str(rd),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 with (rd/'replay.log').open('w') as log:r=subprocess.run(['/usr/bin/xvfb-run','-a','/home/icasula/e3-t96-isolated/replay','/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=log,stderr=log,timeout=240)
 assert r.returncode==0,(label,r.returncode)
 b=(rd/'d13-image0-59d81800.bin').read_bytes();samples={}
 for block,x in [(303,536),(302,520)]:
  samples[block]=[int.from_bytes(bytes(b[((56+k)*1440+x)*2+c] for k in range(4)),'little') for c in range(2)]
 original=Path('/home/icasula/e3-t96-isolated/baseline')
 assert (rd/'d10-image1-59d81800.bin').read_bytes()==(original/'d10-image1-59d81800.bin').read_bytes(), 'earlier d10 changed'
 orig=(original/'d13-image0-59d81800.bin').read_bytes()
 assert all(b[((y*1440+512)*2):((y*1440+528)*2)]==orig[((y*1440+512)*2):((y*1440+528)*2)] for y in range(48,64)), '302 changed'
 results.append(dict(label=label,target=target,channel_order='V,U',samples=samples));(bank/'probes.json').write_text(json.dumps(results,indent=2));print(results[-1],flush=True)
