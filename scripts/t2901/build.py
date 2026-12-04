from pathlib import Path
import argparse,subprocess,hashlib,json,importlib.util,re
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--git',default='git');p.add_argument('--git-repo');p.add_argument('--inputs',required=True,type=Path);p.add_argument('--helper-commit',required=True);p.add_argument('--build',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--candidate',type=Path);p.add_argument('--native-smoke',action='store_true');a=p.parse_args();g=a.git_repo or str(a.repo);a.build.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
def git(*args):return subprocess.check_output([a.git,'-C',g,*args])
commit=git('rev-parse','HEAD').decode().strip();assert not git('status','--porcelain');a.helper_commit=git('rev-parse',a.helper_commit+'^{commit}').decode().strip()
manifest=json.loads((a.inputs.parent/'e1-execution.json').read_text())['inputs'];inputs={}
for n in ['tree.cpp','machine.h','recomp_context.h','bank.cpp']:
 assert sha(a.inputs/n)==manifest[n];inputs[n]=sha(a.inputs/n);(a.build/n).write_bytes((a.inputs/n).read_bytes())
exports={}
for path in ['tests/t2894/flags.h','tests/t2894/install.py','scripts/t2901/timing.inc','scripts/t2901/diagnostics_off.h','scripts/t2893/contract.h']:
 rev=a.helper_commit if path.startswith('tests/') else commit;raw=git('show',rev+':'+path);exports[path]=dict(commit=rev,sha256=hashlib.sha256(raw).hexdigest());(a.build/Path(path).name).write_bytes(raw)
spec=importlib.util.spec_from_file_location('install',a.build/'install.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
(a.build/'tree.cpp').write_text(mod.patch_shifts((a.build/'tree.cpp').read_text()));(a.build/'recomp_context.h').write_text(mod.patch_context((a.build/'recomp_context.h').read_text()))
bank=(a.build/'bank.cpp').read_text();lo=bank.index('static bool run(');hi=bank.index('int main()',lo);bank=bank[:lo]+(a.build/'timing.inc').read_text()+bank[hi:]
bank=bank.replace('int main(){','int main(){\n repetitions=getenv("ME1_TIMING_REPEATS")?strtoul(getenv("ME1_TIMING_REPEATS"),nullptr,10):256;assert(repetitions>0&&repetitions<=4096);')
bank=bank.replace('unique_pcs=%u','diagnostics=OFF').replace('cases,callbacks,unique_pcs','cases,callbacks')
bank=bank.replace(' printf("PASS cases=', ' printf("{\\"kind\\":\\"timing\\",\\"traversals\\":%llu,\\"ns\\":%llu,\\"ns_per_traversal\\":%.9f,\\"checksum\\":%llu,\\"diagnostics\\":false}\\n",(unsigned long long)timing_traversals,(unsigned long long)timing_ns,double(timing_ns)/timing_traversals,(unsigned long long)timing_checksum);\n printf("PASS cases=')
(a.build/'bank.cpp').write_text(bank)
is_candidate=bool(a.candidate)
candidate_origin=str(a.candidate) if a.candidate else None
if a.candidate:
 raw=a.candidate.read_bytes();assert re.findall(rb'#include\s+"([^"]+)"',raw)==[b'contract.h'],'Unexpected candidate include closure'
 (a.build/'candidate.cpp').write_bytes(raw);a.candidate=a.build/'candidate.cpp'
if not a.candidate:
 (a.build/'adapter.cpp').write_text('#include "machine.h"\nextern "C" uint64_t candidate_budget(GuestContext*c,uint64_t q){if(!q||c->rip==0x300000||c->rip==0x1234cafe)return 0;tree_step(c);return 1;}\n');a.candidate=a.build/'adapter.cpp'
# No LTO: keep real external calls to the selected backend observable in disassembly.
cc=['g++'] if a.native_smoke else ['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-static','-march=armv8-a']
cmd=cc+['-std=c++17','-O2','-fno-strict-aliasing','-I'+str(a.build),'-include',str(a.build/'diagnostics_off.h'),str(a.build/'tree.cpp'),str(a.build/'bank.cpp'),str(a.candidate),'-Wl,-Map='+str(a.out/'timing.map'),'-o',str(a.out/'timing.elf')]
compiled={str(p):sha(p) for p in a.build.iterdir() if p.suffix in ('.h','.cpp','.inc','.py')};compiled[str(a.candidate)]=sha(a.candidate);r=subprocess.run(cmd,capture_output=True,text=True);(a.out/'build.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
nm=subprocess.check_output(['nm',str(a.out/'timing.elf')],text=True);assert 't2893_dispatch' not in nm and 't2893_write' not in nm and 'candidate_dispatches' not in nm
objdump='objdump' if a.native_smoke else 'aarch64-linux-gnu-objdump';dis=subprocess.check_output([objdump,'-d',str(a.out/'timing.elf')],text=True);assert '<candidate_budget>' in dis;assert re.search(r'\b(?:bl|call)\s+[0-9a-fx]+\s+<candidate_budget>',dis)
(a.out/'timing.nm').write_text(nm);(a.out/'timing.disassembly').write_text(dis)
assert all(sha(Path(n))==h for n,h in compiled.items())
receipt=dict(task='T2901',commit=commit,helper_commit=a.helper_commit,inputs=inputs,exports=exports,compiled_inputs=compiled,command=cmd,binary=dict(path=str(a.out/'timing.elf'),sha256=sha(a.out/'timing.elf')),diagnostics=False,candidate_origin=candidate_origin,candidate_source_sha256=sha(a.candidate),backend='candidate' if is_candidate else 'instruction',scope='Only tree execution timed; setup, dirty-page restoration, all state/write validation and warmup outside timing. Two clock reads per traversal included; no timer-overhead subtraction. Warmup captures final-different pages, repeat restores those pages, validates context/changed pages each repetition and complete memory at end. No LTO; candidate_budget call retained. Separate equivalence receipt required before Thor pairs.')
(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt['binary']))
