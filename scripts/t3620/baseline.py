"""Reuse selected worker ownership bank and the existing suspended-ASC regression."""
import pathlib,sys,subprocess
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
s=(R/'scripts/t2004/worker_bank.py').read_text().replace('/tmp/me1-build/t2004/worker','/tmp/me1-build/t3620/ownership')
stub='namespace T3157 {enum {OnSubmit,Flush}; struct Scope {template<class...T>Scope(T...){} };} template<class...T>void lift_r0v3_admit(T...){} namespace T2736 {template<class...T>void Emit(T...){} template<class T>auto Id(T p){return uintptr_t(p);} template<class...T>void Enter(T...){} template<class...T>void Leave(T...){} } namespace T3018 {void Leave(){}template<class...T>void Enter(T...){} } template<class T>auto r0p_ticket(T t){return t;}\n#define RV_CP_DONE 0\n#define RV_BIND 0\nnamespace AmdGpu {'
s=s.replace("(W/'worker.cpp').write_text(cpp)","cpp=cpp.replace('namespace AmdGpu {',"+repr(stub)+")\n(W/'worker.cpp').write_text(cpp)")
# Keep subprocess extraction interface of the existing bank.
sys.argv=[str(R/'scripts/t2004/worker_bank.py'),str(R),str(O)]
exec(compile(s,'T2004-reused','exec'))
