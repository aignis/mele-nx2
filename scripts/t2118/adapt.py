"""Apply T2117's bounded IR compatibility cut to the isolated T2112 candidate."""
from pathlib import Path
import subprocess,hashlib,json
R=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');C=O/'candidate';OLD=O.parent/'t2112-portable-sharp-fetch/candidate';B='17feab403969d90aca6a0e206d6b1325fe2f4a70';P='shader_recompiler/ir/'
def base(p):return subprocess.check_output(['git','-C',str(R),'show',B+':renderer/base133/base/'+p]).decode()
def put(p,s):d=C/p;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(s.encode())
keep=['shader_recompiler/resource.h',P+'opcodes.inc',P+'srt_gvn_table.h',P+'passes/srt.h',P+'passes/resource_pass.h',*[P+'passes/'+n+'.cpp' for n in ['resource_discover_pass','flatten_extended_userdata_pass','resource_patching_pass']]]
for p in keep:put(p,(OLD/p).read_text())
# Preserve local Inst/Identity, SSA and CFG. No RegTag or new structurizer.
put(P+'opcodes.h',base(P+'opcodes.h'))
put(P+'debug_print.h',base(P+'debug_print.h').replace('"src/common/types.h"','"common/types.h"'))
put(P+'passes/srt_runtime.h',(R/'scripts/t2118/srt_runtime.h').read_text())
p=P+'passes/srt.h';s=(C/p).read_text().replace('inline constexpr u32 SRT_PROGRAM_VERSION = 2;', 'inline constexpr u32 SRT_PROGRAM_MAGIC = 0x53525432;\ninline constexpr u32 SRT_PROGRAM_VERSION = 2;');put(p,s)
p=P+'value.h';s=base(p).replace('    [[nodiscard]] IR::Inst* TryInstRecursive() const;', '    [[nodiscard]] IR::Inst* TryInstRecursive() const;\n    [[nodiscard]] IR::Inst* TryInst() const { return type == Type::Opaque ? inst : nullptr; }');put(p,s)
p=P+'reg.h';s=base(p).replace('    BitField<32, 16, u64> pc;', '    BitField<24, 1, u64> sharp_source;\n    BitField<32, 16, u64> pc;\n    BitField<48, 16, u64> flatbuf_off_dw;');put(p,s)
p=P+'ir_emitter.h';s=base(p).replace('    [[nodiscard]] F32 GetPatch(', '    [[nodiscard]] U32 GetPcLo(const U32& pc);\n    [[nodiscard]] Value ImageHandle(const Value& low, const Value& high);\n\n    [[nodiscard]] F32 GetPatch(');put(p,s)
p=P+'passes/ir_passes.h';s=base(p).replace('#include "shader_recompiler/ir/program.h"', '#include "shader_recompiler/ir/program.h"\n#include "shader_recompiler/ir/passes/resource_pass.h"').replace('void ResourceTrackingPass(IR::Program& program, const Profile& profile);','ResourceDiscoveryList ResourceDiscoverPass(IR::Program& program, const Profile& profile);\nvoid ResourcePatchingPass(Info& info, const ResourceDiscoveryList& resources, const Profile& profile);');put(p,s)
p='shader_recompiler/resource.h';s=(C/p).read_text().replace('    bool is_written{};', '    u8 instance_attrib{};\n    bool is_written{};',1);put(p,s)
p=P+'srt_gvn_table.h';s=(C/p).read_text().replace('    u32 GetValueNumber(IR::Value v) {','    u32 GetValueNumber(IR::Value v) {\n        v = v.Resolve();');put(p,s)
# Reuse local phi traversal and original CFG dominance selection, returning producer.
local=base(P+'passes/resource_tracking_pass.cpp');helpers=local[local.index('using SharpSources ='):local.index('void PatchBufferSharp(')]
helpers=helpers[:helpers.index('SharpLocation SharpLocationFromSource')]+helpers[helpers.index('SharpLocation TrackSharp'):]
helpers=helpers.replace('SharpLocation TrackSharp(', 'const IR::Inst* TrackSharpProducer(')
helpers=helpers.replace('    ASSERT(current_parent.cfg_block);','    if (!current_parent.cfg_block) return nullptr;').replace('        ASSERT(block->cfg_block);','        if (!block->cfg_block) return nullptr;').replace('            ASSERT(dominator->cfg_block);','            if (!dominator->cfg_block) return nullptr;')
helpers=helpers.replace('if (i != j && IsCfgBlockDominatedBy','if (i != j && block != dominator && IsCfgBlockDominatedBy')
helpers=helpers.replace('    ASSERT_MSG(sources.size() == 1, "Unable to deduce sharp source");\n    return SharpLocationFromSource(sources[0]);','    return sources.size() == 1 ? sources[0] : nullptr;')
helpers=helpers.replace('inst->GetOpcode() == IR::Opcode::ReadConst;', 'inst->GetOpcode() == IR::Opcode::ReadConst ||\n           inst->GetOpcode() == IR::Opcode::ReadConstBuffer;')
a=helpers.index('    if (sources.empty())');b=helpers.index('    return sources;',a);helpers=helpers[:a]+helpers[b:]
helpers=helpers.replace('    queue.push(handle);','    queue.push(handle);\n    visited.push_back(handle);')
# Only Resolve values; TryInst remains raw. The recursive accessor is existing local code.
p=P+'passes/resource_discover_pass.cpp';s=(C/p).read_text();a=s.index('static bool IsSharpSource');b=s.index('struct StridePatchResult',a);s=s[:a]+s[b:]
a=s.index('IR::Inst* FindSharpSource(');b=s.index('void MarkReadConstBufferSharpSources',a)
normalize='''void NormalizeSharp(SharpReference& sharp, const IR::Block& consumer) {
    for (u32 i = 0; i < sharp.num_dwords; ++i) {
        auto value = sharp.dwords[i].Resolve();
        if (value.IsImmediate()) { sharp.dwords[i] = value; continue; }
        const auto* source = TrackSharpProducer(value.Inst(), consumer);
        sharp.dwords[i] = source ? IR::Value(const_cast<IR::Inst*>(source)) : IR::Value{};
    }
}

'''
s=s[:a]+helpers+normalize+s[b:];s=s.replace('#include "common/assert.h"','#include <queue>\n#include "shader_recompiler/frontend/control_flow_graph.h"\n#include "common/assert.h"')
s=s.replace('.TryInst()', '.Resolve().TryInst()').replace('.Inst()', '.InstRecursive()')
# Normalize gathered words before pattern matching and producer selection after it.
s=s.replace('= handle->Arg(i);','= handle->Arg(i).Resolve();').replace('= tsharp_low->Arg(i);','= tsharp_low->Arg(i).Resolve();').replace('= tsharp_high->Arg(i);','= tsharp_high->Arg(i).Resolve();').replace('= sampler->Arg(i);','= sampler->Arg(i).Resolve();')
for name in ['vsharp','tsharp','ssharp']:s=s.replace('    MarkReadConstBufferSharpSources('+name+');','    NormalizeSharp('+name+', block);\n    MarkReadConstBufferSharpSources('+name+');')
# Pattern readers must reject immediate/Phi subexpressions, not dereference/assert.
s=s.replace('inst->Arg(0).IsImmediate() ? inst->Arg(1).InstRecursive() : inst->Arg(0).InstRecursive()', 'inst->Arg(0).IsImmediate() ? inst->Arg(1).Resolve().TryInst() : inst->Arg(0).Resolve().TryInst()')
s=s.replace('if (prod->GetOpcode() != IR::Opcode::GetPcLo)', 'if (!prod || prod->GetOpcode() != IR::Opcode::GetPcLo)')
for name,expr in [('prod0','inst->Arg(0)'),('prod0_arg0','prod0->Arg(0)'),('prod1','inst->Arg(1)'),('prod2','inst->Arg(2)')]:
 s=s.replace(expr+'.InstRecursive();',expr+'.Resolve().TryInst();')
 s=s.replace('if ('+name+'->GetOpcode()', 'if (!'+name+' || '+name+'->GetOpcode()')
s=s.replace('    ASSERT(prod0_arg0->GetOpcode() != IR::Opcode::Phi);','    if (!prod0_arg0 || prod0_arg0->GetOpcode() == IR::Opcode::Phi) return {value, {}, false};').replace('    ASSERT(prod2->GetOpcode() != IR::Opcode::Phi);','    if (!prod2 || prod2->GetOpcode() == IR::Opcode::Phi) return {value, {}, false};')
s=s.replace('prod1->GetOpcode() != IR::Opcode::BitwiseAnd32 || prod1->Arg(1).U32()', 'prod1->GetOpcode() != IR::Opcode::BitwiseAnd32 || !prod1->Arg(1).IsImmediate() || prod1->Arg(1).U32()')
put(p,s)
p=P+'passes/flatten_extended_userdata_pass.cpp';s=(C/p).read_text().replace('.TryInst()', '.Resolve().TryInst()').replace('.Inst()', '.InstRecursive()').replace('user_list[inst->Arg(1)]','user_list[inst->Arg(1).Resolve()]').replace('info.srt_info.program.clear();','info.srt_info.program = {SRT_PROGRAM_MAGIC,SRT_PROGRAM_VERSION};')
s=s.replace('IR::Inst* addr = inst.Arg(0).InstRecursive();', 'IR::Inst* addr = inst.Arg(0).Resolve().TryInst();\n    if (!addr || addr->NumArgs() < 2) return;')
s=s.replace('IR::Inst* base = inst->Arg(0).InstRecursive();', 'IR::Inst* base = inst->Arg(0).Resolve().TryInst();\n        if (!base || base->NumArgs() < 2) continue;')
s=s.replace('ASSERT_MSG(IsReadConstSource(base->Arg(0)), \"ReadConst base low not from constant memory\");', 'if (!IsReadConstSource(base->Arg(0))) continue;')
s=s.replace('ASSERT_MSG(IsReadConstSource(base->Arg(1)), \"ReadConst base high not from constant memory\");', 'if (!IsReadConstSource(base->Arg(1))) continue;')
put(p,s)
p=P+'passes/resource_patching_pass.cpp';s=(C/p).read_text().replace('.TryInst()', '.Resolve().TryInst()').replace('.Inst()', '.InstRecursive()').replace('auto dword = sharp.dwords[i];','auto dword = sharp.dwords[i].Resolve();\n        if (dword.IsEmpty()) { sharp_fetch.offsets[i] = UNKNOWN_LOCATION; continue; }');put(p,s)
record=dict(task='T2118',recipe='T2117_ORCHESTRATOR',base_commit=B,production_modified=False,ready=False,files=[dict(path=str(p.relative_to(C)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(C.rglob('*')) if p.is_file()],excluded=['RegTag','SSARepair','LowerPhis','new structurizer']);(O/'adaptation.json').write_text(json.dumps(record,indent=2));print('candidate files',len(record['files']))
