"""Resolve the ReadLane delta with the local Identity/Phi contract, not new SSA."""
from pathlib import Path
import re,json,hashlib
O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');p=Path('shader_recompiler/ir/passes/readlane_elimination_pass.cpp');s=(O/'merge-conflicts'/p).read_text()
s,n=re.subn(r'<<<<<<<[^\n]*\n(.*?)=======\n.*?>>>>>>>[^\n]*\n',lambda m:m.group(1),s,flags=re.S);assert n==1
s=s.replace('if (std::ranges::all_of(phi_args,','if (arg0 != IR::Value(new_phi) && std::ranges::all_of(phi_args,')
s=s.replace('worklist.push_back(phi_value.Inst());','if (auto* producer = IR::Value(phi_value).Resolve().TryInst()) worklist.push_back(producer);')
s=s.replace('if (phi->GetOpcode() == IR::Opcode::Void)', 'if (phi->GetOpcode() != IR::Opcode::Phi)')
s=s.replace('const IR::Value op{phi->Arg(i)};','const IR::Value op{phi->Arg(i).Resolve()};').replace('ASSERT(!same.IsEmpty());','if (same.IsEmpty()) continue; // Pure Phi cycle has no accredited source.')
assert not any(x in s for x in ['<<<<<<<','>>>>>>>','RegTag']);dest=O/'candidate'/p;dest.write_bytes(s.encode());(O/'readlane-resolution.json').write_text(json.dumps(dict(conflicts_resolved=n,policy='Keep local Identity-aware trivialization; retain source-less cyclic Phi, normalize worklist producers, skip identities already simplified',sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),ready=False),indent=2));print('ReadLane resolution prepared')
