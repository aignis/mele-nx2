"""Add original-CFG provenance cases to the real three-pass/ReadLane fixture."""
from pathlib import Path
O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');s=(O/'pipeline_readlane.cpp').read_text()
extra=r'''
static void CfgCase(unsigned mode){
 std::printf("CFG mode=%u\n",mode);std::fflush(stdout);trace.clear();
 Common::ObjectPool<IR::Inst> pool(128);IR::Block a(pool),b(pool),join(pool);Gcn::Block entry{},ac{},bc{},jc{};entry.branch_true=&ac;entry.branch_false=&bc;
 a.cfg_block=&ac;b.cfg_block=&bc;join.cfg_block=&jc;ac.branch_true=mode==1?&bc:&jc;bc.branch_true=&jc;
 Info info{};IR::Program program(info);program.blocks={&a,&b,&join};program.post_order_blocks={&join,&b,&a};Profile profile{};std::array<u32,16> ud{};
 AmdGpu::Buffer sharp{};sharp.base_address=0x300;sharp.num_records=16;auto raw=std::bit_cast<std::array<u32,4>>(sharp);std::copy(raw.begin(),raw.end(),ud.begin()+2);ud[6]=0x380;info.user_data=ud;
 auto make=[&](IR::Block& block,IR::Opcode op,std::initializer_list<IR::Value> args){return &*block.PrependNewInst(block.end(),op,args);};
 auto get=[&](IR::Block& block,u32 r){return make(block,IR::Opcode::GetUserData,{IR::Value(IR::ScalarReg(r))});};
 auto* left=get(a,2);auto* right=get(mode==2?a:b,6);auto* phi=pool.Create(IR::Opcode::Phi,static_cast<u32>(IR::Type::U32));phi->SetParent(&join);join.Instructions().push_back(*phi);
 if(mode==3)phi->AddPhiOperand(&join,IR::Value(phi));else {phi->AddPhiOperand(&a,IR::Value(left));phi->AddPhiOperand(mode==2?&a:&b,IR::Value(right));}
 auto* handle=make(join,IR::Opcode::CompositeConstructU32x4,{IR::Value(phi),IR::Value(get(join,3)),IR::Value(get(join,4)),IR::Value(get(join,5))});
 auto* load=make(join,IR::Opcode::ReadConstBuffer,{IR::Value(handle),IR::Value(u32(0))});auto resources=Optimization::ResourceDiscoverPass(program,profile);Optimization::FlattenExtendedUserdataPass(program);Optimization::ResourcePatchingPass(info,resources,profile);
 auto result=info.buffers[load->Arg(0).U32()].GetSharp(info);if(mode==1){sharp.base_address=0x380;Check(result==sharp);}else Check(result==AmdGpu::Buffer::Null());Check(trace.empty());
 for(auto* block:program.blocks)for(auto& inst:*block)inst.ClearArgs();
}
'''
s=s.replace('Pipeline(bool extended,bool unknown,int lane_mode=0)', 'Pipeline(int extended,bool unknown,int lane_mode=0)')
old='if(extended){ud[0]=0x100;'
new='if(extended==2){ud[2]=0x100;ud[4]=16;std::copy(raw.begin(),raw.end(),arena.begin()+0x100/4);auto* table=make(IR::Opcode::CompositeConstructU32x4,{IR::Value(ud_inst(2)),IR::Value(ud_inst(3)),IR::Value(ud_inst(4)),IR::Value(ud_inst(5))});for(u32 i=0;i<4;i++)words[i]=IR::Value(make(IR::Opcode::ReadConstBuffer,{IR::Value(table),IR::Value(i)}));}else if(extended){ud[0]=0x100;'
assert old in s;s=s.replace(old,new)
s=s.replace('int main(){',extra+'\nint main(){');s=s.replace('std::puts("REAL_PIPELINE_READLANE_CYCLIC_PHI_PASS")','Pipeline(2,false);CfgCase(0);CfgCase(1);CfgCase(2);CfgCase(3);std::puts("REAL_PIPELINE_CFG_READLANE_PASS")');(O/'pipeline_cfg.cpp').write_bytes(s.encode());print('prepared ten real pipeline cases')
