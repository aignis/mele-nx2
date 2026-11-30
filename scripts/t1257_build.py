from pathlib import Path
import json,subprocess,hashlib,shutil,os
R=Path(__file__).resolve().parents[1];O=R/'out/t1257';B=Path('/home/icasula/e2-t1214-profiler');BO=B/'out/t1214';N='107-profiler-fixed-ME1';OLD='105-profiler-on-ME1';D=R/'runtime/switch'/('build-'+N);BD=B/'runtime/switch'/('build-'+OLD);T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(c,p,cwd=R,env=None):
 with p.open('w') as f:subprocess.run(list(map(str,c)),cwd=cwd,env=env,stdout=f,stderr=f,check=True)
def main():
 subprocess.run(['git','merge-base','--is-ancestor','f7b799af','HEAD'],cwd=R,check=True)
 O.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True);assert not (R/'runtime/switch'/(N+'.elf')).exists()
 expected=json.loads((BO/'on/objects.json').read_text())['candidate'];assert {p.name:sha(p) for p in BD.glob('*.o')}==expected
 for p in BD.iterdir():
  if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(p,D/p.name)
 for n in ['lift-gen','pd3-gen','codex-imports']:
  dest=R/'out'/n
  if not dest.exists():dest.symlink_to(B/'out'/n,target_is_directory=True)
 source=BO/'overlay/lift_session.c';text=source.read_text();needle='int lift_session_fatal_write(const char *data,unsigned long size){pf_switch_failure();'
 assert text.count(needle)==1;text=text.replace(needle,'int lift_session_fatal_write(const char *data,unsigned long size){')
 assert text.count('pf_switch_failure();')==2
 (O/'lift_session.c').write_text(text)
 import difflib
 (O/'transport.patch').write_text(''.join(difflib.unified_diff(source.read_text().splitlines(True),text.splitlines(True),fromfile='105/lift_session.c',tofile='107/lift_session.c')))
 assert (O/'transport.patch').read_bytes()==(R/'tests/t1257/transport.patch').read_bytes()
 args=json.loads((BO/'runtime-commands.json').read_text())['lift_session.o'];args=[str(O/'lift_session.c') if x==str(source) else str(D/'lift_session.o') if x==str(BO/'runtime/lift_session.o') else x for x in args];args[args.index('-MF')+1]=str(O/'lift_session.o.d');run(args,O/'compile-session.log');assert sha(D/'lift_session.o')!=expected['lift_session.o']
 # Freeze approved archive members, replacing only the parameterized adapter.
 old=json.loads((BO/'on/configuration.json').read_text());ar=T+'ar';members=subprocess.check_output([ar,'t',str(BO/'on/libguest_profiler_switch.a')],text=True).splitlines();libdir=O/'library';libdir.mkdir()
 for n in members:(libdir/n).write_bytes(subprocess.check_output([ar,'p',str(BO/'on/libguest_profiler_switch.a'),n]));assert sha(libdir/n)==old['members'][n]
 adapter=old['command'];adapter=[x.replace('-DPF_DELAY_SECONDS=180','-DPF_DELAY_SECONDS=210') if x.startswith('-DPF_DELAY_SECONDS=') else str(libdir/'switch_capture.c.o') if x==str(BO/'on/switch_capture.c.o') else x for x in adapter];run(adapter,O/'compile-adapter.log');run([ar,'rcs',O/'libguest_profiler_switch.a',*[libdir/n for n in members]],O/'archive.log')
 changed=[n for n in members if sha(libdir/n)!=old['members'][n]];assert changed==['switch_capture.c.o']
 # Exact 105 link recipe and opt-in profiler library; no integration HEAD source compilation.
 shutil.copy2(B/'runtime/switch/Makefile.runtime-lift',R/'runtime/switch/Makefile.runtime-lift')
 for n in ['patch_replay_libgcc.py','t22_check_two_core_corpus.py']:
  shutil.copy2(B/'scripts'/n,R/'scripts'/n)
 prior=json.loads((BO/'on/link-command.json').read_text());cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('T1214_PROFILER_LIB='+str(O/'libguest_profiler_switch.a')) if x.startswith('T1214_PROFILER_LIB=') else x for x in cmd]
 env=os.environ|prior['env'];write(O/'recipe.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch'),reference105_nro_sha256=sha(B/'dist'/(OLD+'.nro')),integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',compile_session=args,compile_adapter=adapter,source105_sha256=sha(source),source107_sha256=sha(O/'lift_session.c'),adapter_source_sha256=sha(B/'runtime/switch/profiler/switch_capture.c'),library_original_members=old['members'],library_members={n:sha(libdir/n) for n in members},configuration=dict(enabled=True,delay_from_pc_bind_seconds=210,duration_seconds=45,hz=100,depth=512,records=8192),correction='Only remove failure notification from diagnostic transport; explicit lift_session_failure/buffer_failure hooks retained'))
 for name in ['runtime/switch/Makefile.runtime-lift','scripts/t22_check_two_core_corpus.py']:
  dest=O/'effective-build'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/name,dest)
 run(cmd,O/'run-link.log',R/'runtime/switch',env)
 actual={p.name:sha(p) for p in D.glob('*.o')};changes=[n for n in actual if actual[n]!=expected[n]];assert changes==['lift_session.o'],changes
 write(O/'objects.json',dict(base105=expected,candidate=actual,changed=changes,assembly_and_guest_and_hooks='UNCHANGED',archive_changed_members=changed))
 print('107 CLEAN LINK PASS; only lift_session.o and archive switch_capture.c.o changed',flush=True)
if __name__=='__main__':main()
