"""Resolve the ReadLane delta with the local Identity/Phi contract, not new SSA."""
from pathlib import Path
import re,json,hashlib
O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');p=Path('shader_recompiler/ir/passes/readlane_elimination_pass.cpp');s=(O/'merge-conflicts'/p).read_text()
out=[];mode=0;n=0
for line in s.splitlines(keepends=True):
 if line.startswith('<<<<<<<'):mode=1;n+=1;continue
 if mode==1 and line.startswith('======='):mode=2;continue
 if mode==2 and line.startswith('>>>>>>>'):mode=0;continue
 if mode!=2:out.append(line)
s=''.join(out);assert n==2 and mode==0
s=s.replace('            IR::Inst* prod = inst.Arg(0).InstRecursive();','            IR::Inst* prod = inst.Arg(0).Resolve().TryInst();\n            if (!prod) continue;\n            IR::Value replacement{};')
s=s.replace('if (std::ranges::all_of(phi_args,','if (arg0 != IR::Value(new_phi) && std::ranges::all_of(phi_args,')
s=s.replace('worklist.push_back(phi_value.Inst());','if (auto* producer = IR::Value(phi_value).Resolve().TryInst()) worklist.push_back(producer);')
s=s.replace('if (phi->GetOpcode() == IR::Opcode::Void)', 'if (phi->GetOpcode() != IR::Opcode::Phi)')
s=s.replace('const IR::Value op{phi->Arg(i)};','const IR::Value op{phi->Arg(i).Resolve()};').replace('ASSERT(!same.IsEmpty());','if (same.IsEmpty()) continue; // Pure Phi cycle has no accredited source.')
assert not any(x in s for x in ['<<<<<<<','>>>>>>>','RegTag']);dest=O/'candidate'/p;dest.write_bytes(s.encode());(O/'readlane-resolution.json').write_text(json.dumps(dict(conflicts_resolved=n,policy='Keep local Identity-aware trivialization; retain source-less cyclic Phi, normalize worklist producers, skip identities already simplified',sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),ready=False),indent=2));print('ReadLane resolution prepared')
