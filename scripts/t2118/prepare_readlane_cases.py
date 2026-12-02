"""Extend the real-pass fixture with accredited ReadLane and cyclic-Phi cases."""
from pathlib import Path
O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');s=(O/'pipeline_cases.cpp').read_text();s=s.replace('Pipeline(bool extended,bool unknown)', 'Pipeline(bool extended,bool unknown,int lane_mode=0)')
s=s.replace(' auto* handle=make(', ''' if(lane_mode){
  IR::Value wave=words[0];
  if(lane_mode==1)wave=IR::Value(make(IR::Opcode::WriteLane,{words[0],words[0].Resolve(),IR::Value(u32(0))}));
  words[0]=IR::Value(make(IR::Opcode::ReadLane,{wave,IR::Value(u32(0))}));
 }
 auto* handle=make(''')
s=s.replace(' auto resources=Optimization::ResourceDiscoverPass', ' Optimization::ReadLaneEliminationPass(program);\n auto resources=Optimization::ResourceDiscoverPass')
s=s.replace('if(unknown)Check(result==AmdGpu::Buffer::Null());else', 'if(unknown||lane_mode==2)Check(result==AmdGpu::Buffer::Null());else')
s=s.replace('Pipeline(false,true);std::puts(', 'Pipeline(false,true);Pipeline(false,false,1);Pipeline(false,false,2);Pipeline(false,true,3);std::puts(')
s=s.replace('REAL_DISCOVER_FLATTEN_PATCHING_PASS', 'REAL_PIPELINE_READLANE_CYCLIC_PHI_PASS');(O/'pipeline_readlane.cpp').write_bytes(s.encode());print('prepared six real pipeline cases')
