from pathlib import Path
import argparse,subprocess,json,hashlib,time,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--git',default='git');p.add_argument('--git-repo');p.add_argument('--repo',type=Path,required=True);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--build',type=Path,required=True);p.add_argument('--candidate',type=Path);p.add_argument('--helpers-commit');p.add_argument('--resume-flags',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);a.build.mkdir(parents=True,exist_ok=True)
gitrepo=a.git_repo or str(a.repo);src=a.repo/'scripts/t2893';commit=subprocess.check_output([a.git,'-C',gitrepo,'rev-parse','HEAD'],text=True).strip();# Preserve unrelated worktree edits; export all compiled task sources from commit blobs.
inputs={n:sha(a.inputs/n) for n in ['tree.cpp','machine.h','recomp_context.h','bank.cpp']}
manifest=json.loads((a.inputs.parent/'e1-execution.json').read_text())['inputs']
for n,h in inputs.items():assert h==manifest[n],(n,h,manifest.get(n))
exports={}
for n in ['contract.h','self_candidate.cpp','compare.inc']:
 raw=subprocess.check_output([a.git,'-C',gitrepo,'show',commit+':scripts/t2893/'+n]);(a.build/n).write_bytes(raw);exports[n]=hashlib.sha256(raw).hexdigest()
helpers={}
if a.helpers_commit:
 a.helpers_commit=subprocess.check_output([a.git,'-C',gitrepo,'rev-parse',a.helpers_commit+'^{commit}'],text=True).strip()
 assert len(a.helpers_commit)==40
 for n in ['flags.h','install.py']:
  raw=subprocess.check_output([a.git,'-C',gitrepo,'show',a.helpers_commit+':tests/t2894/'+n]);(a.build/n).write_bytes(raw);helpers[n]=hashlib.sha256(raw).hexdigest()
(a.build/'tree.cpp').write_bytes((a.inputs/'tree.cpp').read_bytes());(a.build/'recomp_context.h').write_bytes((a.inputs/'recomp_context.h').read_bytes())
if a.helpers_commit:
 import importlib.util
 spec=importlib.util.spec_from_file_location('t2894_install',a.build/'install.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 (a.build/'recomp_context.h').write_text(mod.patch_context((a.build/'recomp_context.h').read_text()))
 (a.build/'tree.cpp').write_text(mod.patch_shifts((a.build/'tree.cpp').read_text()))
h=(a.inputs/'machine.h').read_text();h=h.replace('template<class T> struct CheckedMemory', 'extern "C" void t2893_write(uint64_t,const void*,size_t);\ntemplate<class T> struct CheckedMemory');old='memcpy(c->mem_base+address,&value,sizeof value);';assert h.count(old)==1;h=h.replace(old,'t2893_write(address,&value,sizeof value);'+old);(a.build/'machine.h').write_text(h)
bank=(a.inputs/'bank.cpp').read_text();lo=bank.index('static bool run(');hi=bank.index('int main()',lo);bank=bank[:lo]+(a.build/'compare.inc').read_text()+bank[hi:];bank=bank.replace(' printf("PASS cases=', ' assert(interior_seen[0]&&interior_seen[1]&&interior_seen[2]);\n fprintf(stderr,"T2893 reference_dispatches=%llu candidate_dispatches=%llu candidate_budget_calls=%llu zero_checks=%llu checkpoints=%llu writes=%llu interior_cuts=%llu\\n",(unsigned long long)reference_dispatches,(unsigned long long)candidate_dispatches,(unsigned long long)candidate_budget_calls,(unsigned long long)zero_checks,(unsigned long long)checkpoints,(unsigned long long)writes_compared,(unsigned long long)interior_cuts);\n printf("PASS cases=');bank=bank.replace('tree_step(&c)','reference_step(&c)');bank=bank.replace('static bool run(', 'static void check_entry(const GuestContext&);\nstatic bool run(',1).replace('reference_step(&c);reference_dispatches++;','check_entry(c);reference_step(&c);reference_dispatches++;')
(a.build/'bank.cpp').write_text(bank)
if a.resume_flags:
 raw=subprocess.check_output([a.git,'-C',gitrepo,'show',commit+':scripts/t2898/resume.inc']);(a.build/'resume.inc').write_bytes(raw);exports['resume.inc']=hashlib.sha256(raw).hexdigest()
 bank=(a.build/'bank.cpp').read_text().replace('int main(){',(a.build/'resume.inc').read_text()+'\nint main(){\n resume_flags_check();')
 (a.build/'bank.cpp').write_text(bank)
raw=subprocess.check_output([a.git,'-C',gitrepo,'show',commit+':scripts/t2903/emit.py']);(a.build/'emit.py').write_bytes(raw)
import importlib.util
spec=importlib.util.spec_from_file_location('t2903_emit',a.build/'emit.py');em=importlib.util.module_from_spec(spec);spec.loader.exec_module(em)
candidate_text,stats=em.emit((a.build/'tree.cpp').read_text());(a.build/'candidate.cpp').write_text(candidate_text)
raw=subprocess.check_output([a.git,'-C',gitrepo,'show',commit+':scripts/t2903/directed.inc']);(a.build/'directed.inc').write_bytes(raw)
bank=(a.build/'bank.cpp').read_text().replace('int main(){',raw.decode()+'\nint main(){\n directed_check();')
bank=bank.replace(' printf(\"PASS cases=', ' fprintf(stderr,\"T2903 directed_entries=%u directed_checks=%u avoided_dispatches=%llu\\n\",directed_entries,directed_checks,(unsigned long long)(reference_dispatches-candidate_dispatches));\n printf(\"PASS cases=')
(a.build/'bank.cpp').write_text(bank)
(a.out/'emitter.json').write_text(json.dumps(stats,indent=2))
candidate=a.candidate or a.build/'candidate.cpp';before={str(x):sha(x) for x in a.build.iterdir() if x.suffix in ('.h','.cpp','.inc')};before[str(candidate)]=sha(candidate)
cc=['g++','-std=c++17','-O2','-fno-strict-aliasing','-I'+str(a.build)];commands=[cc+['-Dtree_step=reference_step','-c',str(a.build/'tree.cpp'),'-o',str(a.build/'reference.o')],cc+[str(a.build/'bank.cpp'),str(candidate),str(a.build/'reference.o'),'-o',str(a.out/'comparison.elf')]]
logs=[]
for cmd in commands:
 r=subprocess.run(cmd,capture_output=True,text=True);logs.append(r.stdout+r.stderr);assert r.returncode==0,r.stderr
(a.out/'build.log').write_text('\n'.join(logs));start=time.monotonic();r=subprocess.run([str(a.out/'comparison.elf')],capture_output=True,text=True,timeout=180);(a.out/'run.log').write_text(r.stdout+r.stderr)
assert all(sha(Path(n))==h for n,h in before.items())
receipt=dict(emitter=stats,task='T2903',mode='LINEAR_RUN_COMPARISON',commit=commit,inputs=inputs,helpers_commit=a.helpers_commit,helper_blobs=helpers,resume_flags=a.resume_flags,blob_exports=exports,compiled_inputs=before,commands=commands,reference_object_sha256=sha(a.build/'reference.o'),toolchain=subprocess.check_output(['g++','--version'],text=True),elf_sha256=sha(a.out/'comparison.elf'),returncode=r.returncode,result=r.stdout+r.stderr,seconds=time.monotonic()-start,scope='native differential semantic bank; no QEMU or NRO performance claim; original T2885 ELF unchanged; emitted source inherited by execution hash, partial provenance')
(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2));assert r.returncode==0
