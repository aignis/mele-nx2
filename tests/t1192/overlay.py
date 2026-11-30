# Minimal selected-reference overlay; never changes integration/me1 or other agents.
from pathlib import Path
import argparse,subprocess,json,hashlib,difflib,ast
R=Path(__file__).resolve().parents[2];REF='f3d2e32abe4d41d9b773c97bcdeef722beaf7c57'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--build',type=Path,required=True);a=p.parse_args();o=a.out.resolve();assert o.is_relative_to(R/'out');o.mkdir(parents=True,exist_ok=False)
def old(name):return subprocess.check_output(['git','-C',str(R),'show',REF+':'+name],text=True)
changes={};name='runtime/switch/source/runtime_lift.c';s=old(name);anchor='    lift_overlay_runtime_init();';assert s.count(anchor)==1
changes[name]=(s,s.replace(anchor,'    { extern void lift_cpp_decode_boot(void) __attribute__((weak));\n      if(lift_cpp_decode_boot) lift_cpp_decode_boot(); }\n'+anchor))
name='runtime/switch/Makefile.runtime-lift';s=old(name);anchor='LDFLAGS += @$(CORPUS_RSP)';assert s.count(anchor)==1
changes[name]=(s,s.replace(anchor,anchor+'\n# T1192: opt-in C++ archive; ARM64 reference remains the default.\nifneq ($(strip $(T1192_CPP_LIB)),)\nLDFLAGS += -Wl,--whole-archive $(T1192_CPP_LIB) -Wl,--no-whole-archive\nendif'))
name='scripts/t22_check_two_core_corpus.py';s=old(name);anchor='paths=[Path(x) for x in shlex.split(Path(sys.argv[1]).read_text())]';assert s.count(anchor)==1
block="if os.environ.get('T1192_CORPUS_RECEIPT'):\n receipt=json.loads(Path(os.environ['T1192_CORPUS_RECEIPT']).read_text())\n assert set(receipt)=={'code_125.o'}\n item=receipt['code_125.o'];assert expected['code_125.o']==item['original_sha256']\n assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256']\n expected['code_125.o']=item['sha256']\n"
changes[name]=(s,s.replace(anchor,block+anchor));ast.parse(changes[name][1])
for base in ['lift_cpp_decode.cpp','lift_cpp_core_model.h','lift_cpp_decode_adapter.S','lift_cpp_decode_select.c','lift_cpp_ordered_access.h']:
 name='runtime/switch/source/'+base;missing=subprocess.run(['git','-C',str(R),'cat-file','-e',REF+':'+name],capture_output=True).returncode;assert missing,'unexpected decode C++ module in selected reference';source=(a.build/'variant.cpp') if base=='lift_cpp_decode.cpp' else (R/'tests/t1192/select.c') if base=='lift_cpp_decode_select.c' else R/name;changes[name]=('',source.read_text())
patch=[];stage=o/'apply-check';stage.mkdir()
for name,(before,after) in changes.items():
 if before:
  f=stage/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(before)
 f=o/'files'/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(after)
 patch.append('diff --git a/'+name+' b/'+name+'\n'+('new file mode 100644\n' if not before else '')+''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile='a/'+name if before else '/dev/null',tofile='b/'+name)))
pp=o/'overlay84.patch';pp.write_text(''.join(patch));cmd=['git','-C',str(R),'apply','--check','--directory='+str(stage.relative_to(R)),str(pp)];subprocess.run(cmd,check=True)
subprocess.run(['git','-C',str(R),'apply','--directory='+str(stage.relative_to(R)),str(pp)],check=True)
for name,(_,data) in changes.items():assert (stage/name).read_text()==data
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
(o/'overlay.json').write_text(json.dumps(dict(status='APPLY_CHECK_AND_ROUNDTRIP_PASS',reference=REF,reference_nro_sha256='4846aa86bc4e962e72233fceffbf2301b5cffd54632d166bd6f6e04bdfd991f8',patch_sha256=sha(pp),files={n:dict(before_sha256=hashlib.sha256(v[0].encode()).hexdigest() if v[0] else None,after_sha256=hashlib.sha256(v[1].encode()).hexdigest()) for n,v in changes.items()},boot_hook='Before lift_overlay_runtime_init and before guest-thread startup,once only.',composition='E2 applies overlay84.patch to selected integration/me1 reference,retains all graphics/HLE/configuration receipts,compiles destination runtime_lift.o,replaces only code125 through checked response file and links the supplied archive; clean run-link/check_nro/review remain mandatory.',limits='Source compatibility and patch roundtrip are checked here; no target NRO or physical test is claimed.'),indent=2)+'\n');print('E2 OVERLAY84 PASS',len(changes),'files')
