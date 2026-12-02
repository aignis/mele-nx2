// Exercise the current real IR contract; never supply a candidate TryInst shim.
#include <cstdio>
#include <cstdlib>
#include "shader_recompiler/ir/value.h"
namespace Common::Log {
std::unordered_map<std::string_view, std::shared_ptr<spdlog::logger>> ALL_LOGGERS;
}
namespace Common { std::string GetCurrentThreadName() { return "ir-contract"; } }
void assert_fail_impl() { std::abort(); }
[[noreturn]] void unreachable_impl() { std::abort(); }
static unsigned checks;
static void Check(bool ok, const char* name) {
    if (!ok) { std::fprintf(stderr,"FAIL %s\n",name); std::exit(1); }
    ++checks; std::printf("PASS %s\n", name);
}
int main() {
    using namespace Shader::IR;
    Value immediate(u32(37));
    Check(immediate.IsImmediate() && immediate.TryInstRecursive()==nullptr, "immediate has no instruction source");
    Inst source(Opcode::GetUserData,0); source.SetArg(0,Value(ScalarReg(2)));
    Inst other(Opcode::GetUserData,0); other.SetArg(0,Value(ScalarReg(4)));
    Inst alias(Opcode::Identity,0); alias.SetArg(0,Value(&source));
    Inst nested(Opcode::Identity,0); nested.SetArg(0,Value(&alias));
    Check(Value(&source).TryInstRecursive()==&source,"direct user data source retained");
    Check(Value(&nested).Inst()==&nested && Value(&nested).TryInstRecursive()==&source,"raw instruction differs from recursive source");
    Check(Value(&nested).Resolve()==Value(&source),"nested identities resolve to original source");
    Inst constant_alias(Opcode::Identity,0); constant_alias.SetArg(0,immediate);
    Check(Value(&constant_alias).IsImmediate() && Value(&constant_alias).TryInstRecursive()==nullptr && Value(&constant_alias).U32()==37,"identity wrapping immediate is not an instruction source");
    Inst ambiguous(Opcode::Phi,static_cast<u32>(Type::U32));
    ambiguous.AddPhiOperand(nullptr,Value(&source)); ambiguous.AddPhiOperand(nullptr,Value(&other));
    Check(Value(&ambiguous).IsPhi() && Value(&ambiguous).TryInstRecursive()==&ambiguous && ambiguous.NumArgs()==2,"distinct phi sources stay ambiguous before provenance analysis");
    ambiguous.ClearArgs(); constant_alias.ClearArgs(); nested.ClearArgs(); alias.ClearArgs(); other.ClearArgs(); source.ClearArgs();
    Check(source.UseCount()==0 && other.UseCount()==0,"fixture clears def-use links");
    std::printf("IR_CONTRACT_PASS checks=%u scope=BASELINE_ONLY\n",checks);
}
